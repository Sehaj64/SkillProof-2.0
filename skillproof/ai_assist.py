from __future__ import annotations
import json
import urllib.error
import urllib.request
import re
import uuid
from typing import Any
import google.generativeai as genai
from skillproof.models import Question, SkillCandidate, ScoredAssessment
from skillproof.report import evidence_status, gap_priority, gap_reason, learning_plan_rows

# Configuration for stability
GEMINI_MODEL = "gemini-3.5-flash"
EMBEDDING_MODEL = "models/gemini-embedding-2"

# These endpoints are now handled by the SDK
GEMINI_ENDPOINT = "SDK_MANAGED"
OPENROUTER_ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "openrouter/auto"
DEFAULT_ENDPOINT = GEMINI_ENDPOINT
DEFAULT_MODEL = GEMINI_MODEL

def configure_genai(api_key: str):
    """Configures the official Google Generative AI SDK."""
    genai.configure(api_key=api_key.strip())

def call_gemini_native(api_key: str, system_message: str, user_prompt: str, history: list[dict[str, str]] = None) -> str:
    """Uses official SDK for robust communication."""
    configure_genai(api_key)
    
    # Initialize model with system instruction
    model = genai.GenerativeModel(
        model_name=GEMINI_MODEL,
        system_instruction=system_message
    )
    
    # Process history
    chat_history = []
    if history:
        for turn in history:
            role = "user" if turn["role"] == "user" else "model"
            chat_history.append({"role": role, "parts": [turn["content"]]})
            
    # Start chat and get response
    chat = model.start_chat(history=chat_history)
    try:
        response = chat.send_message(user_prompt)
        return response.text.strip()
    except Exception as e:
        raise RuntimeError(f"Gemini SDK Error: {str(e)}")

def assessment_payload(scored: ScoredAssessment, learning_style: str, weekly_hours: int) -> dict[str, Any]:
    return {
        "overall_score": scored.overall_score,
        "recommendation": scored.recommendation,
        "skills": [
            {
                "name": r.name,
                "score": r.total_score,
                "level": r.level,
                "gap_reason": gap_reason(r),
                "evidence": r.evidence[:3]
            } for r in scored.skill_results
        ]
    }

def parse_json_object(text: str) -> dict[str, Any]:
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except: pass
    return {}

def generate_assessment_question(skill: SkillCandidate, question: Question, api_key: str, endpoint: str, model: str, seniority: str = "Mid-Level", prior_turns: list[dict[str, str]] = None) -> dict[str, str]:
    system = (
        f"You are a Technical Interviewer for a {seniority} role. "
        "STRICT RULE: Avoid repetitive patterns. Do NOT always start with 'Can you tell me...'. "
        "VARY YOUR STYLE: Mix between scenario-based questions, troubleshooting challenges, and architectural tradeoffs. "
        "Your goal is to verify technical claims with ONE deep-dive question. "
        "Return JSON: {\"question\": \"...\", \"interviewer_intent\": \"...\"}"
    )
    user = f"Seniority Level: {seniority}\nSkill: {skill.name}\nJD Mentions: {skill.jd_mentions[:2]}\nResume Claims: {skill.resume_evidence[:2]}"
    
    res = call_gemini_native(api_key, system, user, prior_turns)
    data = parse_json_object(res)
    return {"question": data.get("question", res), "interviewer_intent": data.get("interviewer_intent", f"Verify {seniority} level expertise")}

def generate_adaptive_follow_up(skill: SkillCandidate, question: Question, displayed_question: str, answer_text: str, api_key: str, endpoint: str, model: str, seniority: str = "Mid-Level") -> dict[str, str]:
    system = (
        f"You are a Senior Technical Architect auditing a candidate's answer for a {seniority} role. "
        "STRICT RULE: Be direct and conversational. No generic fluff. "
        "If the answer is vibe-only: Challenge them on specific metrics or implementation steps. "
        "If the answer is strong: Drill into a specific 'What if?' scenario, a tradeoff, or a failure state they encountered. "
        "Return JSON: {\"response_feedback\": \"...\", \"follow_up\": \"...\"}"
    )
    user = f"Role Seniority: {seniority}\nSkill: {skill.name}\nQuestion Asked: {displayed_question}\nAnswer: {answer_text}"
    
    res = call_gemini_native(api_key, system, user)
    data = parse_json_object(res)
    return {"response_feedback": data.get("response_feedback", "Got it."), "follow_up": data.get("follow_up", res)}

def generate_personalized_learning_plan(scored: ScoredAssessment, learning_style: str, weekly_hours: int, api_key: str, endpoint: str, model: str) -> list[dict[str, Any]]:
    system = (
        "You are a Technical Mentor. Create a structured upskilling roadmap.\n"
        "STRICT RULES:\n"
        "1. GAP ANALYSIS: State which technical signal was missing in the interview.\n"
        "2. PROOF ARTIFACT: Define a technical project to prove mastery.\n"
        "3. ACCURACY: Base everything on the provided assessment data.\n"
        "Return JSON: {\"plans\": [{\"skill\": \"...\", \"priority\": \"...\", \"gap_analysis\": \"...\", \"target_level\": \"...\", \"estimated_hours\": \"...\", \"course_path\": [], \"proof_artifact\": \"...\", \"retest_prompt\": \"...\"}]}"
    )
    user = json.dumps(assessment_payload(scored, learning_style, weekly_hours))
    
    res = call_gemini_native(api_key, system, user)
    data = parse_json_object(res)
    plans = data.get("plans", [])
    for p in plans:
        p.setdefault("why_now", p.get("gap_analysis", "Critical gap identified"))
    return plans

def generate_ai_review(scored: ScoredAssessment, learning_style: str, weekly_hours: int, api_key: str, endpoint: str, model: str) -> str:
    system = (
        "You are a Technical Lead. Audit this candidate's assessment.\n"
        "1. IDENTIFY: Which resume claims were successfully proven?\n"
        "2. EXPOSE: Which claims were identified as risks/gaps?\n"
        "3. ROI: What is the business impact of hiring vs. upskilling this specific candidate?\n"
        "Write 2 professional paragraphs."
    )
    user = json.dumps(assessment_payload(scored, learning_style, weekly_hours))
    return call_gemini_native(api_key, system, user)

def generate_ai_answer_audit(skill: SkillCandidate, question: Question, displayed_question: str, answer_text: str, api_key: str, endpoint: str, model: str, seniority: str = "Mid-Level") -> dict[str, Any]:
    system = (
        f"You are a NEUTRAL and OBJECTIVE Technical Subject Matter Expert auditing a {seniority} level candidate's answer for the skill '{skill.name}'.\n"
        "Your goal is to provide a fair technical evaluation. Do NOT penalize for brevity if the technical core is correct.\n"
        "SCORING GUIDELINES:\n"
        "1. ACCURACY (0-45): Focus on technical correctness. Is the explanation accurate for the level? (e.g. 40+ for precise, correct answers).\n"
        "2. DEPTH (0-25): Look for mentions of tradeoffs, constraints, or 'why'. High scores for explaining the 'how' and 'why'.\n"
        "3. CONFIDENCE (0-10): Is the answer grounded in real work? (e.g. mentions of specific tasks, components, or results).\n"
        "STRICT RULE: Be professional and unbiased. A direct, 1-2 sentence technically perfect answer should score higher than a long, generic paragraph.\n"
        "Return JSON: {\"assessment_score\": int, \"depth_score\": int, \"confidence_score\": int, \"reason_codes\": [\"code1\", \"code2\"]}"
    )
    user = (
        f"Skill: {skill.name}\n"
        f"Context (JD): {skill.jd_mentions[:1]}\n"
        f"Context (Resume): {skill.resume_evidence[:1]}\n"
        f"Question Asked: {displayed_question}\n"
        f"Candidate Answer: {answer_text}"
    )
    
    res = call_gemini_native(api_key, system, user)
    data = parse_json_object(res)
    return {
        "assessment_score": data.get("assessment_score", 0),
        "depth_score": data.get("depth_score", 0),
        "confidence_score": data.get("confidence_score", 0),
        "reason_codes": data.get("reason_codes", ["ai_audit_complete"])
    }

def transcribe_audio(audio_bytes: bytes, api_key: str) -> str:
    """Uses official SDK for multimodal transcription with silence handling."""
    configure_genai(api_key)
    model = genai.GenerativeModel(model_name="gemini-3.5-flash")
    
    try:
        response = model.generate_content([
            "Transcribe this audio precisely. If the audio is silent, empty, or contains no decipherable speech, output exactly 'NO_SPEECH_DETECTED' and nothing else.",
            {"mime_type": "audio/wav", "data": audio_bytes}
        ])
        text = response.text.strip()
        if text == "NO_SPEECH_DETECTED" or not text:
            return ""
        return text
    except Exception as e:
        raise RuntimeError(f"Voice Transcription SDK Error: {str(e)}")

def generate_embedding(text: str, api_key: str) -> list[float]:
    """Uses official SDK for embeddings."""
    configure_genai(api_key)
    try:
        result = genai.embed_content(
            model=EMBEDDING_MODEL,
            content=text[:8000],
            task_type="retrieval_document",
            output_dimensionality=768
        )
        return result['embedding']
    except Exception as e:
        raise RuntimeError(f"Vector Embedding SDK Error: {str(e)}")

def fact_check_claim(claim: str, api_key: str) -> str:
    body = {
        "api_key": api_key,
        "query": f"Fact check technical claim: {claim}",
        "search_depth": "advanced",
        "max_results": 3
    }
    url = "https://api.tavily.com/search"
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            results = "\n".join([f"- {r['content']}" for r in res_data.get("results", [])])
            return results or "No direct evidence found on the public web."
    except Exception as e:
        return f"Fact check unavailable: {str(e)}"
def execute_code_sandbox(code: str, api_key: str, chaos_mode: bool = False) -> dict[str, str]:
    import os
    import textwrap
    try:
        os.environ["E2B_API_KEY"] = api_key.strip()
        from e2b import Sandbox
        
        # Automatically clean up copy-paste indentation errors
        clean_code = textwrap.dedent(code).strip()
        
        # Check if the installed e2b module requires Sandbox.create()
        if hasattr(Sandbox, "create"):
            # E2B >= 1.0.0 uses Sandbox.create() with no arguments (reads from environ)
            sandbox = Sandbox.create()
        else:
            # E2B < 1.0.0 expects template and api_key
            sandbox = Sandbox(template="base", api_key=api_key.strip())
            
        with sandbox:
            if hasattr(sandbox, "commands"):
                if chaos_mode:
                    sandbox.commands.run("export DATABASE_URL='localhost:9999'")
                sandbox.files.write("/home/user/main.py", clean_code)
                execution = sandbox.commands.run("python /home/user/main.py")
                return {"stdout": execution.stdout, "stderr": execution.stderr, "error": ""}
            else:
                if chaos_mode:
                    sandbox.process.start("export DATABASE_URL='localhost:9999'").wait()
                sandbox.filesystem.write("/home/user/main.py", clean_code)
                execution = sandbox.process.start("python /home/user/main.py")
                execution.wait()
                return {"stdout": execution.stdout, "stderr": execution.stderr, "error": ""}
    except Exception as e:
        return {"stdout": "", "stderr": str(e), "error": f"Sandbox error: {str(e)}"}

def mutate_report(markdown_report: str, target_format: str, api_key: str, endpoint: str, model: str) -> str:
    system = (
        f"You are a Content Mutation Engine. Your task is to transform technical assessment data into a specialized '{target_format}' format.\n"
        "STRICT RULE: Do not invent data. Maintain all core scores and findings.\n"
    )
    if target_format == "Architect Technical Spec":
        system += "FORMAT: Focus on technical detail, architectural debt, and 'how' things were implemented. Use technical language."
    elif target_format == "HR Memo":
        system += "FORMAT: Use a high-level, business-first tone. Focus on risk/reward, soft skills, and time-to-value for the company."
    elif target_format == "ATS JSON Payload":
        system += "FORMAT: Output ONLY valid JSON for an Applicant Tracking System. Include fields for skills, scores, and risk flags."
    user = f"Mutate the following assessment report into the specified format:\n\n{markdown_report}"
    return call_gemini_native(api_key, system, user)
