# 🛡️ SkillProof AI 2.0: Enterprise Talent Engine

> A resume tells you what someone claims to know — SkillProof 2.0 proves it with Agentic AI, Multimodal Interaction, and Real-time Fact-Checking.

**SkillProof AI 2.0** is an enterprise-grade talent assessment platform evolved from the Deccan AI Catalyst hackathon. It transitions from a document scanner into a persistent, multi-agent interviewing suite designed for Senior Technical roles.

## 🚀 2.0 Enterprise Scaling Features

### 1. Persistent Vector Memory (Historical Benchmarking)
- **Tech:** ChromaDB + Gemini Embeddings (`text-embedding-004`).
- **Feature:** Remembers every candidate interaction to establishment historical benchmarks.
- **ROI:** Detects reused answers across candidates and identifies "1-in-1000" elite talent by comparing profiles against the entire database.

### 2. Multimodal Voice Agent (Speech-to-Text)
- **Tech:** Gemini 1.5 Flash + `audio_recorder_streamlit`.
- **Feature:** Candidates can speak their answers directly. Gemini transcribes audio in real-time, preserving technical nuance.
- **Vibe:** Transitions the app from a "Form" into a "Live Interview."

### 3. Real-time Web Fact-Checking
- **Tech:** Tavily Search + LangChain.
- **Feature:** The "Auditor Agent" actively searches technical documentation to verify if a candidate's mentioned library versions or framework features actually exist.
- **Impact:** Prevents "confident hallucination" by candidates during technical deep-dives.

### 4. Automated Live Coding (E2B Sandbox)
- **Tech:** E2B Code Interpreter.
- **Feature:** Directly execute Python code snippets in a secure cloud sandbox.
- **Logic:** Recruiters can trigger live coding tasks to verify if a candidate's logic actually runs and produces the correct output.

### 5. Professional & Neutral Scoring
- **Logic:** Overhauled heuristic engine that values technical accuracy over verbosity.
- **Accuracy:** Integrated AI-driven "Smart Audits" using Gemini 3.1 Pro to perform Senior Architect level reviews of every answer.

---

## 🛠️ Setup & Scaling
1. **Initialize Environment:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Secrets Configuration (.streamlit/secrets.toml):**
   ```toml
   GEMINI_API_KEY = "..."
   TAVILY_API_KEY = "..." # For Web Fact-Checking
   E2B_API_KEY = "..."    # For Live Coding
   ```
3. **Run Platform:**
   ```bash
   streamlit run app.py
   ```

---
**SkillProof 2.0:** Built for depth, accuracy, and enterprise scalability.
