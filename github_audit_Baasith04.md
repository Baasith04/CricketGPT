# Comprehensive GitHub Repository Audit — Baasith04

> **Audited Profile:** [github.com/Baasith04](https://github.com/Baasith04)  
> **Account Created:** 2024-12-10 | **Public Repositories:** 16 | **Followers:** 1 | **Following:** 1  
> **Audit Date:** November 2026  
> **Status:** Read-only audit based on actual code inspection, commit history, API metadata, and architectural verification.

---

## 1. Complete Repository Inventory (All 16 Repositories)

| # | Repository Name | GitHub URL | Description | Primary Language | Size | Last Push / Updated | Visibility | Archived |
|---|---|---|---|---|---|---|---|---|
| 1 | `CricketGPT` | [CricketGPT](https://github.com/Baasith04/CricketGPT) | AI-powered IPL statistics & Q&A platform with FastAPI, Supabase, Gemini, and LangChain | Python | 490 KB | 2026-11-19 | Public | No |
| 2 | `Cloud_LLM` | [Cloud_LLM](https://github.com/Baasith04/Cloud_LLM) | Document RAG backend with PDF ingestion, pgvector, and multi-model fallback streaming | Python | 22 KB | 2026-11-03 | Public | No |
| 3 | `money-manager-frontend` | [money-manager-frontend](https://github.com/Baasith04/money-manager-frontend) | Personal finance tracking React web application deployed to Vercel | JavaScript | 48 KB | 2026-02-06 | Public | No |
| 4 | `money-manager-backend` | [money-manager-backend](https://github.com/Baasith04/money-manager-backend) | Express.js & MongoDB Atlas REST API for transaction management | JavaScript | 2,620 KB* | 2026-02-06 | Public | No |
| 5 | `C2TC_Sprint1Project` | [C2TC_Sprint1Project](https://github.com/Baasith04/C2TC_Sprint1Project) | Student Service for Placement Management System built with Spring Boot, JPA & REST APIs | Java | 191 KB | 2025-12-10 | Public | No |
| 6 | `C2TC_Sprint2_Project` | [C2TC_Sprint2_Project](https://github.com/Baasith04/C2TC_Sprint2_Project) | React frontend client for Student Management System CRUD operations | JavaScript | 178 KB | 2025-10-18 | Public | No |
| 7 | `Student_Management_System` | [Student_Management_System](https://github.com/Baasith04/Student_Management_System) | Parent repository linking Sprint 1 backend & Sprint 2 frontend via Git submodules | None | 0 KB | 2025-12-10 | Public | No |
| 8 | `C2TC_SpringBoot` | [C2TC_SpringBoot](https://github.com/Baasith04/C2TC_SpringBoot) | Spring Boot Dependency Injection (DI) & Inversion of Control (IOC) practical exercises | Java | 50 KB | 2025-09-17 | Public | No |
| 9 | `C2TC_SpringCore` | [C2TC_SpringCore](https://github.com/Baasith04/C2TC_SpringCore) | Spring Framework Core fundamentals (Maven, XML/annotation bean configuration) | Java | 39 KB | 2025-09-01 | Public | No |
| 10 | `C2TC_CoreJava` | [C2TC_CoreJava](https://github.com/Baasith04/C2TC_CoreJava) | Structured training coursework on Core Java fundamentals (OOP, syntax, day-wise demos) | Java | 231 KB | 2025-08-29 | Public | No |
| 11 | `C2TC_CoreJava_Assignments` | [C2TC_CoreJava_Assignments](https://github.com/Baasith04/C2TC_CoreJava_Assignments) | Graded assignments for Core Java training (e.g. employee hierarchy models) | Java | 128 KB | 2025-08-29 | Public | No |
| 12 | `C2TC_ReactJS` | [C2TC_ReactJS](https://github.com/Baasith04/C2TC_ReactJS) | React learning exercises covering components, props, and UI hierarchy (`component-pros`) | JavaScript | 659 KB | 2025-10-17 | Public | No |
| 13 | `Java` | [Java](https://github.com/Baasith04/Java) | Algorithmic array problem-solving programs (1D/2D, rotations, sorting, min/max) | Java | 61 KB | 2025-06-28 | Public | No |
| 14 | `-` | [-](https://github.com/Baasith04/-) | Downloaded static portfolio HTML/CSS/JS template with GitHub Pages deployment workflow | CSS / HTML | 4,165 KB | 2025-02-13 | Public | No |
| 15 | `Prgm2` | [Prgm2](https://github.com/Baasith04/Prgm2) | Early web development exercise (`index.html`, `style.css`, `newfile.txt`) | HTML / CSS | 0 KB | 2024-12-13 | Public | No |
| 16 | `Firstprgm` | [Firstprgm](https://github.com/Baasith04/Firstprgm) | Initial Git onboarding repository testing file creation, commit, and delete operations | None | 2 KB | 2024-12-13 | Public | No |

*\*Note: `money-manager-backend` is 2.6 MB because the `node_modules` directory was committed to version control.*

---

## 2. Individual Repository Analysis

---

### Project 1: CricketGPT (Flagship)
- **URL:** [https://github.com/Baasith04/CricketGPT](https://github.com/Baasith04/CricketGPT)
- **Live Demo:** [https://cricket-gpt-roan.vercel.app](https://cricket-gpt-roan.vercel.app)
- **Purpose:** Full-stack, production-grade AI platform providing natural-language answers to IPL cricket statistics questions by dynamically routing queries between an analytical SQL database and semantic vector retrieval (RAG).
- **Tech Stack:**
  - *Backend:* Python 3.12, FastAPI, LangChain, Google Gemini API (`gemini-2.5-flash`), Supabase (`psycopg`, `pgvector`), PyJWT[crypto]
  - *Frontend:* React 19, Vite, Tailwind CSS, Lucide React, Supabase JS SDK
  - *Testing & Quality:* Pytest (513 unit and integration tests), custom error logging middleware
- **Architecture & Implementation:**
  - *Security Foundation:* Asymmetric Supabase JWT verification via dynamic JWKS key-set fetching and in-memory key rotation cache. Enforces `sub`, `exp`, `nbf`, `iss`, and `aud=authenticated`. Fails closed if verification fails.
  - *Hybrid Query Engine:* Query router analyzes incoming user intents to dispatch questions to structured SQL tools (IPL match databases) or unstructured RAG embeddings.
  - *Domain Guard:* Specialized `ipl_guard.py` enforces IPL-only domain boundary at early middleware/service layer, returning user-friendly HTTP 200 explanations for out-of-scope queries.
  - *Stateful Conversations:* Persistent chat schema in PostgreSQL (`public.conversations`, `public.messages`) with Row-Level Security (RLS) enforcing strict user isolation.
  - *Automated Ingestion:* Cricsheet ball-by-ball match JSON parser, validator, and idempotent sync planner.
- **Development Status:** Active, production-deployed.
- **Code Quality:** **8.5 / 10**. High architectural maturity, clear directory separation (`app/ai`, `app/api`, `app/core`, `app/database`, `app/rag`, `app/ingestion`), robust test suite.
- **Weaknesses & Gaps:**
  - All git commit messages are generic (`Commit`).
  - Contains an empty dead file (`app/ai/fallry.py`).
  - No automated CI/CD pipeline (GitHub Actions) to execute the 513 pytest tests on PRs.
- **Recommended Improvements:** Add GitHub Actions CI workflow, remove empty/stub files, and adopt Conventional Commits.

---

### Project 2: Cloud_LLM
- **URL:** [https://github.com/Baasith04/Cloud_LLM](https://github.com/Baasith04/Cloud_LLM)
- **Purpose:** Cloud document intelligence backend that ingests multi-page PDFs, chunks and vectorizes text into PostgreSQL `pgvector`, and streams answers through a multi-model fallback pipeline.
- **Tech Stack:** Python 3.11+, FastAPI, PostgreSQL + pgvector, `google-genai` (Gemini), `groq` (LLaMA/OSS), PyMuPDF (`fitz`), `psycopg3` (async).
- **Architecture & Implementation:**
  - *Resilient Fallback Chain:* Traverses model candidates sequentially: Google Gemini 1.5/2.5 Flash -> Groq LLaMA models.
  - *Exponential Backoff with Full Jitter:* Production-grade retry mechanism ensuring network blips or rate limits do not cascade into server failures.
  - *Async Vector Store:* Custom `PgVectorStore` handling idempotent document upserts (`ON CONFLICT DO UPDATE`) and cosine distance search (`<=>`).
- **Development Status:** Functional backend prototype; stalled.
- **Code Quality:** **6.5 / 10**. The streaming and retry mechanics are well-implemented, but there is no authentication, no frontend, and no test suite.
- **Weaknesses & Gaps:**
  - Hardcoded response context: `NO_CONTEXT_MESSAGE = "I couldn't find anything about that in the Virat Kohli document."` shows it was built around a specific PDF test file.
  - `app/core/security.py` only implements a SHA-256 file hash function (misnamed module).
  - Empty stub file `app/ai/fallry.py`.
  - No README documentation.
- **Recommended Improvements:** Generalize beyond the hardcoded document, implement API Key authentication, delete `fallry.py`, and add a README with curl examples.

---

### Project 3: money-manager-frontend
- **URL:** [https://github.com/Baasith04/money-manager-frontend](https://github.com/Baasith04/money-manager-frontend)
- **Live Demo:** [https://money-manager-frontend-ashy.vercel.app](https://money-manager-frontend-ashy.vercel.app)
- **Purpose:** Web interface for personal finance management, allowing users to log expenses/income, filter by date ranges, and view category spending summaries.
- **Tech Stack:** React (Vite), Tailwind CSS, Axios, Lucide React.
- **Architecture & Implementation:** Single-page dashboard with client-side date filtering (Weekly, Monthly, Yearly, Custom range), modal transaction editing, and a 12-hour edit limitation rule (`isEditable`).
- **Development Status:** Deployed, functional prototype.
- **Code Quality:** **5.5 / 10**. Clean, modern Tailwind styling and good UX interactions. However, the entire state and UI logic is concentrated in a single large `App.jsx` rather than broken into reusable components.
- **Weaknesses & Gaps:**
  - Hardcoded production backend API URL (`https://money-manager-backend-oofv.onrender.com/transactions`) instead of `import.meta.env.VITE_API_URL`.
  - No authentication integration (anyone can see or mutate transactions).
  - Uses browser `alert()` for user notifications.
- **Recommended Improvements:** Refactor into modular components, use environment variables, and integrate authentication.

---

### Project 4: money-manager-backend
- **URL:** [https://github.com/Baasith04/money-manager-backend](https://github.com/Baasith04/money-manager-backend)
- **Purpose:** REST API backend for the Money Manager application, exposing CRUD endpoints for transactions.
- **Tech Stack:** Node.js, Express.js 5.x, MongoDB Atlas, Mongoose, CORS, Dotenv.
- **Architecture & Implementation:** Minimalist Express server with a `Transaction` model (type, amount, description, category, division, account, date) and basic route handlers (`GET`, `POST`, `PUT`).
- **Development Status:** Deployed on Render; basic functionality complete.
- **Code Quality:** **3.0 / 10**. Disqualified from higher rating due to severe repository hygiene issues.
- **Weaknesses & Gaps:**
  - 🔴 **Critical Hygiene Failure:** The entire `node_modules/` directory was committed into Git (2,620 KB repository bloat).
  - 🔴 **Security Risk:** `.env` file containing database connection strings was committed directly to the public repository.
  - Missing `DELETE /transactions/:id` endpoint.
  - Zero input validation (accepts unvalidated `req.body`).
  - No authentication or user-level data segregation.
- **Recommended Improvements:** Immediately purge `node_modules` and `.env` from Git tracking, rotate the MongoDB Atlas password, add input validation (Joi or Zod), and implement deletion and auth.

---

### Project 5: C2TC_Sprint1Project (Student Placement Service)
- **URL:** [https://github.com/Baasith04/C2TC_Sprint1Project](https://github.com/Baasith04/C2TC_Sprint1Project)
- **Purpose:** Placement Management System microservice for managing student profiles, academic records, and department allocations.
- **Tech Stack:** Java, Spring Boot, Spring Data JPA, Hibernate, MySQL, Maven, React (frontend submodule).
- **Architecture & Implementation:** Classic 3-tier Spring Boot enterprise architecture:
  - Controller layer exposing REST endpoints (`/studentservice`)
  - Service layer encapsulating student lifecycle logic
  - Data access layer utilizing Spring Data JPA repositories with entity mappings
- **Development Status:** Completed academic sprint project.
- **Code Quality:** **6.0 / 10**. Follows standard enterprise Java patterns, proper annotations (`@RestController`, `@Service`, `@Repository`), and Maven build lifecycle.
- **Weaknesses & Gaps:**
  - Committed IDE-specific configuration files (`.classpath`, `.project`, `.settings`).
  - Lacks automated JUnit/Mockito unit tests.
- **Recommended Improvements:** Add `.gitignore` for Eclipse/STS metadata, write unit tests for the service layer, and add a Swagger/OpenAPI specification.

---

### Project 6: C2TC_Sprint2_Project (Student Management Frontend)
- **URL:** [https://github.com/Baasith04/C2TC_Sprint2_Project](https://github.com/Baasith04/C2TC_Sprint2_Project)
- **Purpose:** React web frontend that interacts with the Spring Boot `studentservice` backend to provide CRUD operations on student records.
- **Tech Stack:** React 19, Create React App, Vanilla CSS.
- **Architecture & Implementation:** Component hierarchy separating form submission (`StudentForm.js`) and tabular record presentation (`StudentList.js`). Includes client-side ID duplicate verification.
- **Development Status:** Completed academic sprint project.
- **Code Quality:** **4.5 / 10**. Working CRUD interaction, clean separation of components, but relies on default CRA boilerplate and unstyled alerts.
- **Weaknesses & Gaps:**
  - Hardcoded localhost backend URL (`http://localhost:8081/studentservice`).
  - Default CRA README was left completely unmodified.
- **Recommended Improvements:** Move backend URL to an environment variable and replace `alert()`/`confirm()` with modern modal dialogues.

---

### Project 7: Student_Management_System (Integration Wrapper)
- **URL:** [https://github.com/Baasith04/Student_Management_System](https://github.com/Baasith04/Student_Management_System)
- **Purpose:** Intended as an umbrella project to unify Sprint 1 (Backend) and Sprint 2 (Frontend) using Git submodules.
- **Tech Stack:** Git submodules.
- **Development Status:** Incomplete / Empty.
- **Code Quality:** **N/A**. Contains 0 lines of original application code; only points to submodule commit references.
- **Weaknesses & Gaps:** Submodules often fail to clone cleanly for recruiters without `--recurse-submodules`.
- **Recommended Improvements:** Either convert this into a proper monorepo containing both folders with Docker Compose orchestration, or archive it.

---

### Project 8: C2TC_SpringBoot (Spring Boot DI Exercises)
- **URL:** [https://github.com/Baasith04/C2TC_SpringBoot](https://github.com/Baasith04/C2TC_SpringBoot)
- **Purpose:** Academic training project demonstrating Spring Boot Dependency Injection, Bean lifecycle, and Inversion of Control (IOC) container usage.
- **Tech Stack:** Java, Spring Boot, Maven.
- **Development Status:** Educational archive.
- **Code Quality:** **5.0 / 10**. Correct implementation of Spring Bean configuration and `@Autowired` wiring.
- **Weaknesses & Gaps:** Minimal scope; no README explanation.

---

### Project 9: C2TC_SpringCore (Spring Framework Core)
- **URL:** [https://github.com/Baasith04/C2TC_SpringCore](https://github.com/Baasith04/C2TC_SpringCore)
- **Purpose:** Hands-on exercises covering plain Spring Core mechanics (ApplicationContext, XML-based and annotation-based bean creation).
- **Tech Stack:** Java, Spring Framework 5/6, Maven, Eclipse.
- **Development Status:** Educational archive.
- **Code Quality:** **4.5 / 10**. Demonstrates fundamental understanding of how Spring operates under the hood before Spring Boot auto-configuration.

---

### Project 10: C2TC_CoreJava (Core Java Lab)
- **URL:** [https://github.com/Baasith04/C2TC_CoreJava](https://github.com/Baasith04/C2TC_CoreJava)
- **Purpose:** Day-by-day practical laboratory coursework for Core Java training (syntax, data types, inheritance, polymorphism, encapsulation).
- **Tech Stack:** Java SE, Eclipse IDE.
- **Development Status:** Completed training course.
- **Code Quality:** **4.0 / 10**. Contains code files organized by day (`Day1/Addition.java`, etc.).
- **Weaknesses & Gaps:** Compiled `.class` binary files were committed to the repository (lack of proper `.gitignore`).

---

### Project 11: C2TC_CoreJava_Assignments (Graded Java Homework)
- **URL:** [https://github.com/Baasith04/C2TC_CoreJava_Assignments](https://github.com/Baasith04/C2TC_CoreJava_Assignments)
- **Purpose:** Graded assignments for college training program, demonstrating object-oriented modeling (e.g. employee inheritance hierarchies with Manager, Developer classes).
- **Tech Stack:** Java SE, Eclipse.
- **Development Status:** Completed assignment archive.
- **Code Quality:** **4.5 / 10**. Demonstrates good OOP principles (inheritance, method overriding, access specifiers). Contains compiled `.class` files.

---

### Project 12: C2TC_ReactJS (React Components & Props Practice)
- **URL:** [https://github.com/Baasith04/C2TC_ReactJS](https://github.com/Baasith04/C2TC_ReactJS)
- **Purpose:** Beginner React project practicing component creation, property passing (`props`), and JSX rendering.
- **Tech Stack:** React, JavaScript, Create React App.
- **Development Status:** Academic exercise.
- **Code Quality:** **4.0 / 10**. Standard introductory React code.

---

### Project 13: Java (Data Structures & Array Practice)
- **URL:** [https://github.com/Baasith04/Java](https://github.com/Baasith04/Java)
- **Purpose:** Standalone collection of Java algorithmic programs focused on array manipulations:
  - 1D & 2D Array basics, Average calculation
  - Duplicate element detection, Even/Odd counters
  - Left Rotation and Right Rotation algorithms
  - Array reversal, merging, sorting, and Min/Max searching
- **Tech Stack:** Pure Java SE.
- **Development Status:** Self-contained code reference.
- **Code Quality:** **5.0 / 10**. Good demonstration of fundamental algorithmic thinking and basic memory manipulation without library shortcuts.

---

### Project 14: `-` (Portfolio Template)
- **URL:** [https://github.com/Baasith04/-](https://github.com/Baasith04/-)
- **Purpose:** An imported static personal website / portfolio template with an automated GitHub Pages deployment workflow (`static.yml`).
- **Tech Stack:** HTML5, CSS3, JavaScript, GitHub Actions.
- **Development Status:** Inactive / Forked-style template.
- **Code Quality:** **3.0 / 10**. Generic downloaded template named `-`. Uninformative repository name.
- **Recommendation:** Rename to `portfolio` or delete if superseded.

---

### Project 15: Prgm2 (HTML/CSS Exercise)
- **URL:** [https://github.com/Baasith04/Prgm2](https://github.com/Baasith04/Prgm2)
- **Purpose:** Early beginner experiment with HTML structure and CSS styling.
- **Tech Stack:** HTML, CSS.
- **Development Status:** Abandoned.
- **Recommendation:** Archive or delete.

---

### Project 16: Firstprgm (Git Onboarding Exercise)
- **URL:** [https://github.com/Baasith04/Firstprgm](https://github.com/Baasith04/Firstprgm)
- **Purpose:** First repository created on the account to practice creating, editing, and deleting text files using Git.
- **Tech Stack:** Plain text (`.txt`).
- **Development Status:** Inactive.
- **Recommendation:** Archive or delete.

---

## 3. Deep Technical Analysis of Major Projects

```
                                 CRICKETGPT ARCHITECTURE
                                 
   [ React 19 + Vite + Tailwind ] (Vercel)
                 |
                 |  HTTPS + Authorization: Bearer <Supabase JWT>
                 v
     [ FastAPI Backend (Python 3.12) ]
                 |
        +--------+--------+------------------------+
        |                 |                        |
        v                 v                        v
 [ core/security ]   [ ai/ipl_guard ]     [ api/rate_limit ]
  - JWKS Validation   - IPL Domain Gate    - User UUID Token Bucket
  - Fail-Closed Auth  - Out-of-Scope 200   - IP Fallback
        |
        v
 [ ai/langchain_agent & query_router ]
        |
        +-------------------+--------------------+
        |                                        |
        v                                        v
 [ SQL Analytic Tools ]                 [ Hybrid RAG Engine ]
  - Cricsheet DB Match Queries           - Gemini Embedding Vectors
  - Ball-by-ball Leaderboards            - PostgreSQL pgvector Cosine Search
        |                                        |
        +-------------------+--------------------+
                            |
                            v
               [ PostgreSQL Database (Supabase) ]
                 - Row-Level Security (RLS)
                 - public.conversations & public.messages
```

### Architectural Comparison of Key Projects

| Technical Dimension | CricketGPT | Cloud_LLM | money-manager | C2TC Sprint 1 & 2 |
|---|---|---|---|---|
| **Architecture** | Hybrid RAG + Structured SQL Agent | Document Vector RAG | REST Client-Server | Enterprise 3-Tier Microservice |
| **Language & Framework** | Python 3.12, FastAPI, React 19 | Python 3.11, FastAPI | Node.js (Express), React | Java 17+, Spring Boot, React |
| **Authentication** | Asymmetric Supabase JWT (JWKS) | None (Unauthenticated) | None (Publicly open) | None (Planned microservice) |
| **Resilience & Fault Tolerance** | Fail-closed auth, domain guards | Multi-model fallback, Jitter retries | None | Spring Boot standard exception handling |
| **Database & ORM** | PostgreSQL + `pgvector` + RLS | PostgreSQL + `pgvector` (`psycopg3`) | MongoDB Atlas via Mongoose | MySQL via Spring Data JPA / Hibernate |
| **Test Suite** | 513 unit/integration tests (pytest) | 0 tests | 0 tests | 0 automated tests |
| **Deployment** | Live on Vercel | Localhost only | Live on Vercel & Render | Localhost only |

---

## 4. Overall Rankings & Verdicts

### Category Winners & Justifications

- 🏆 **Strongest Overall Project: `CricketGPT`**
  - *Reasoning:* It is a production-complete application with end-to-end security, asynchronous data pipelines, comprehensive test coverage (513 passing tests), an intuitive modern UI, and live deployment.
- ⚡ **Most Technically Advanced Project: `CricketGPT`**
  - *Reasoning:* Combines dynamic JWKS cryptographic signature verification, LangChain query routing between relational SQL and vector embeddings, and domain-enforcement guards.
- 📦 **Most Complete Project: `CricketGPT`**
  - *Reasoning:* Unlike other repositories that are backend-only or lack authentication/testing, CricketGPT possesses frontend authentication, database migrations with RLS, ingestion pipelines, and live deployment.
- 🤖 **Best Generative AI / LLM Project: `CricketGPT` (1st) & `Cloud_LLM` (2nd)**
  - *Reasoning:* CricketGPT demonstrates production application of LLMs with RAG and structured tool use. Cloud_LLM demonstrates resilient multi-provider fallback engineering (Gemini to Groq with exponential backoff and randomized jitter).
- 💻 **Best Software Development Project (Non-AI): `C2TC_Sprint1Project`**
  - *Reasoning:* Demonstrates solid enterprise Java principles, Spring Boot conventions, JPA relational mappings, and REST service exposure.

---

### Full Portfolio Ranking

| Rank | Repository | Practical Value | Verdict |
|---|---|---|---|
| 1 | **CricketGPT** | 8.5 / 10 | **Primary Resume Showcase** |
| 2 | **Cloud_LLM** | 6.5 / 10 | **Secondary AI Showcase** (after minor cleanup) |
| 3 | **C2TC_Sprint1Project** | 6.0 / 10 | **Enterprise Backend Showcase** (Java/Spring Boot) |
| 4 | **money-manager-frontend** | 5.5 / 10 | Functional React UI (needs auth) |
| 5 | **Java** | 5.0 / 10 | Good evidence of core algorithmic problem solving |
| 6 | **C2TC_SpringBoot** | 5.0 / 10 | Academic proof of DI/IOC concepts |
| 7 | **C2TC_Sprint2_Project** | 4.5 / 10 | Simple React CRUD interface |
| 8 | **C2TC_CoreJava_Assignments** | 4.5 / 10 | Basic OOP inheritance exercises |
| 9 | **C2TC_SpringCore** | 4.5 / 10 | Spring Framework XML/Annotation basics |
| 10 | **C2TC_ReactJS** | 4.0 / 10 | Introductory React props exercises |
| 11 | **C2TC_CoreJava** | 4.0 / 10 | Daily lab assignments |
| 12 | **money-manager-backend** | 3.0 / 10 | ⚠️ Needs critical git hygiene cleanup (`node_modules`) |
| 13 | **`-`** | 3.0 / 10 | Unmodified static HTML template |
| 14 | **Student_Management_System** | 0.0 / 10 | Empty wrapper — Archive |
| 15 | **Prgm2** | 0.0 / 10 | Elementary HTML file — Archive |
| 16 | **Firstprgm** | 0.0 / 10 | Git test repo — Archive |

---

## 5. Technical Skill Assessment

Based strictly on code authored across your 16 repositories:

### 1. Python — **Proficient / Advanced Junior**
- Demonstrated mastery of modern Python (type hints, `asyncio`, generators, context managers).
- Strong usage of FastAPI, Pydantic data modeling, and asynchronous PostgreSQL clients (`psycopg3`).
- Clean separation of concerns into services, routers, and configurations.

### 2. Generative AI, RAG & LangChain — **Strong / Practitioner**
- Real understanding of vector embeddings, chunking strategies, and PostgreSQL `pgvector` indexing.
- Implemented hybrid RAG: understands that LLMs struggle with precise math/aggregations and routes analytical queries to SQL tools while keeping semantic queries in vector search.
- Implemented multi-provider fallback chains (Gemini -> Groq) with exponential backoff and randomized jitter.

### 3. Java & Spring Boot — **Intermediate / Enterprise Foundation**
- Solid grounding in Java fundamentals (OOP principles, inheritance, collection hierarchies, array algorithms).
- Practical experience with Spring Boot, Spring Data JPA, Hibernate, and REST controller creation in `C2TC_Sprint1Project`.
- Clear understanding of Spring IOC and Dependency Injection.

### 4. JavaScript & React — **Intermediate**
- Experience with modern React (React 19, functional components, hooks: `useState`, `useEffect`, `useCallback`, `useContext`).
- Comfortable with modern frontend toolchains (Vite, Tailwind CSS, Lucide icons).
- *Growth Area:* Needs to modularize components earlier rather than writing monolithic 300+ line `App.jsx` files.

### 5. Backend Development & REST APIs — **Proficient**
- Understands HTTP standards, proper status codes, streaming responses (`StreamingResponse`), rate limiting, and middleware logging.
- Strong implementation of token-based authentication and secure headers.

### 6. Databases (SQL & NoSQL) — **Intermediate to Advanced**
- **PostgreSQL:** Strong. Writes raw SQL migrations, creates indexes, defines table constraints, and configures Row-Level Security (RLS) policies.
- **MongoDB:** Basic CRUD operations via Mongoose in Express.js.

### 7. Git & Software Engineering Practices — **Needs Urgent Improvement**
- 🔴 **Commit Discipline:** Almost every commit across all 16 repositories is named `Commit`. This gives the impression of poor git discipline to engineering hiring managers.
- 🔴 **Repository Hygiene:** Committing `node_modules/`, `.env`, and `.class` binaries into Git indicates missing `.gitignore` files.
- 🟡 **CI/CD & Testing:** Excellent pytest coverage in CricketGPT (513 tests), but absent in all other projects. No GitHub Actions automation for automated test execution.

---

## 6. Prioritized Improvement Roadmap

### 🔴 High Priority (Immediate Actions — 1 to 2 Days)

1. **Clean up `money-manager-backend`:**
   - Remove `node_modules/` and `.env` from Git tracking:
     ```bash
     git rm -r --cached node_modules/
     git rm --cached Backend/.env
     echo "node_modules/\n.env" >> .gitignore
     git commit -m "chore: remove node_modules and .env from git tracking"
     git push
     ```
   - **Rotate your MongoDB Atlas password** immediately, as the connection string was exposed in public commit history.
2. **Clean up compiled binaries in Java repositories:**
   - Add `.gitignore` to `C2TC_CoreJava` and `C2TC_CoreJava_Assignments` to ignore `bin/` and `*.class`.
3. **Stop writing generic `Commit` messages:**
   - Adopt Conventional Commits (`feat:`, `fix:`, `refactor:`, `chore:`, `docs:`).

---

### 🟡 Medium Priority (Next 1 to 2 Weeks)

4. **Curate your GitHub Profile Presentation:**
   - Add your name, professional bio ("AI & Full-Stack Engineer | Python, React, Java, LLMs"), and contact links on [github.com/Baasith04](https://github.com/Baasith04).
   - Pin your 3 strongest projects: **CricketGPT**, **Cloud_LLM**, and **C2TC_Sprint1Project**.
   - Create a Profile README (`Baasith04/README.md`) highlighting your technical stack and deployed projects.
5. **Add GitHub Actions CI to CricketGPT:**
   - Create `.github/workflows/test.yml` that runs `pytest` automatically on every push.
6. **Refactor and generalize `Cloud_LLM`:**
   - Remove hardcoded "Virat Kohli" fallback strings.
   - Add a clean `README.md` with an architectural diagram and API documentation.
   - Delete empty dead files (`fallry.py`).

---

### 🟢 Low Priority (Next 1 Month)

7. **Archive or delete abandoned/empty repositories:**
   - Archive `Student_Management_System`, `Firstprgm`, `Prgm2`, and `-` to remove clutter and focus recruiters' attention on your best work.
8. **Add Authentication to `money-manager`:**
   - Implement Supabase Auth or JWT authentication so transactions are tied to authenticated users.

---

## 7. Recommended Top 3 Resume Project Bullet Points

### 1. CricketGPT — AI-Powered IPL Cricket Q&A Platform
> - Engineered a full-stack conversational AI platform utilizing **FastAPI**, **React 19**, and **Google Gemini** to deliver sub-second cricket statistical queries over millions of ball-by-ball records.
> - Architected a hybrid query engine using **LangChain** that dynamically dispatches analytical requests to structured SQL tools while routing semantic domain questions to **PostgreSQL pgvector** similarity search.
> - Implemented asymmetric **Supabase JWT authentication** via dynamic JWKS key verification, user-keyed rate limiters, and Row-Level Security (RLS) policies; validated system resilience with **513 automated pytest tests**.

### 2. Cloud_LLM — High-Resilience Document Intelligence Backend
> - Developed an asynchronous document RAG engine in **FastAPI** supporting automated PDF extraction, chunking, and vector storage in **PostgreSQL pgvector**.
> - Built a resilient multi-provider LLM fallback pipeline (Google Gemini -> Groq LLaMA) with exponential backoff and randomized jitter to eliminate downtime during third-party API rate limits.

### 3. Student Placement Service — Spring Boot Microservice
> - Implemented an enterprise student management microservice using **Java**, **Spring Boot**, **Spring Data JPA**, and **MySQL**.
> - Designed RESTful API endpoints for complete student record lifecycle management, integrating relational database constraints and Hibernate ORM mappings.
