# SwasthyaVaani – Your Health, Your Language

**A multilingual, voice-first platform for accessible and structured patient symptom intake.**

SwasthyaVaani is a healthcare-focused web application designed to make symptom reporting easier through voice and text interaction in multiple Indian languages. It guides patients through a structured conversation, collects relevant health information, and generates an organized summary that healthcare workers can review through a dedicated dashboard.

Built using **Python, FastAPI, SQLite, HTML, CSS, and JavaScript**, the application combines rule-based symptom follow-up with optional AI-assisted summary organization.

> **Important:** SwasthyaVaani is a symptom-intake and information-collection tool. It does not diagnose medical conditions, prescribe medicines, recommend treatment, or replace qualified healthcare professionals or emergency services.

---

## Table of Contents

- [Key Features](#key-features)
- [How SwasthyaVaani Works](#how-swasthyavaani-works)
- [Technology Stack](#technology-stack)
- [Supported Languages](#supported-languages)
- [Application Modules](#application-modules)
- [Getting Started](#getting-started)
- [Docker Deployment](#docker-deployment)
- [Local Installation](#local-installation)
- [Demo Experience](#demo-experience)
- [Environment Configuration](#environment-configuration)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Database and Data Persistence](#database-and-data-persistence)
- [Voice Interaction](#voice-interaction)
- [Privacy and Safety](#privacy-and-safety)
- [Limitations and Future Improvements](#limitations-and-future-improvements)
- [Troubleshooting](#troubleshooting)

---

## Key Features

### 1. Multilingual Symptom Intake
- Supports English, Hindi, Telugu, Tamil, Kannada, and Marathi.
- Allows patients to communicate in their selected language.
- Provides language-aware questions and responses.

### 2. Voice and Text Interaction
- Accepts spoken or typed symptom descriptions.
- Uses browser-based speech recognition where supported.
- Reads questions aloud using browser speech synthesis or fallback audio.

### 3. Adaptive Symptom Follow-Up
- Uses rule-based logic to identify reported symptoms.
- Asks focused follow-up questions based on the patient's responses.
- Collects details such as symptom duration, severity, related symptoms, and previous care.
- Organizes the conversation into structured information.

### 4. Patient Information Management
- Collects patient name, phone number, age, gender, and consent.
- Generates a unique submission reference number.
- Stores patient-reported information in an SQLite database.

### 5. Structured Symptom Summaries
- Organizes the patient's original complaint and follow-up responses.
- Identifies detected symptom labels.
- Highlights unanswered information.
- Displays a keyword-based urgent-symptom warning when applicable.

### 6. Healthcare-Worker Dashboard
- Provides authenticated worker access.
- Displays submitted patient records.
- Supports searching, filtering, and urgent-record identification.
- Allows workers to review submissions, update statuses, and add internal notes.
- Provides a phone-call link for contacting patients.

### 7. Optional AI-Assisted Summaries
- Supports optional integration with the Anthropic Messages API.
- Can help organize symptom information into readable summaries.
- Continues to support rule-based operation when the API key is unavailable.

### 8. Persistent Data Storage
- Uses SQLite for workers, sessions, patient submissions, and notes.
- Supports database migration for older submission records.
- Uses a persistent Docker volume when deployed through Docker Compose.

---

## How SwasthyaVaani Works

The application follows a structured patient-to-healthcare-worker workflow.

### Patient Workflow

1. **Language Selection:** The patient selects their preferred language.
2. **Basic Information:** The patient enters their name, contact number, age, and gender and provides consent.
3. **Symptom Description:** The patient describes their health concern using voice input or text.
4. **Follow-Up Conversation:** The application asks relevant questions to collect additional symptom information.
5. **Summary Generation:** The collected responses are organized into a patient-reported symptom summary.
6. **Submission:** The patient submits the information, which is stored in the database with a unique reference number.

### Healthcare-Worker Workflow

1. The healthcare worker signs in through the dashboard.
2. The worker views submitted patient records.
3. Records can be searched and filtered by relevant criteria.
4. The worker reviews patient details, reported symptoms, and conversation summaries.
5. The worker can update the submission status and add internal notes.
6. The worker can use the patient's contact number to initiate a phone call through the device.

---

## Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Frontend | HTML5, CSS3, JavaScript | User interface and application interactions |
| Backend | Python, FastAPI | API development and application logic |
| Server | Uvicorn | ASGI application server |
| Database | SQLite | Persistent application data |
| Voice Recognition | Browser Web Speech API | Speech-to-text input |
| Voice Output | SpeechSynthesis API | Spoken questions and responses |
| Voice Fallback | Google Translate TTS endpoint | Alternative spoken audio |
| AI Integration | Anthropic Messages API | Optional summary organization |
| Data Validation | Pydantic | API request validation |
| Deployment | Docker, Docker Compose | Containerized application execution |

---

## Supported Languages

SwasthyaVaani is designed to make symptom reporting more accessible through multilingual interaction.

| Language | Language Code |
|---|---|
| English | `en` |
| Hindi | `hi` |
| Telugu | `te` |
| Tamil | `ta` |
| Kannada | `kn` |
| Marathi | `mr` |

Language availability depends on the configured application translations and the speech capabilities of the user's browser and device.

---

## Application Modules

| Module | Description |
|---|---|
| Patient Registration | Collects basic patient details and consent |
| Language Module | Manages language selection and localized interaction |
| Voice Interaction | Handles speech recognition and spoken responses |
| Symptom Intake Engine | Detects reported symptoms and selects follow-up questions |
| Summary Generator | Organizes patient responses into a structured summary |
| Submission Manager | Stores completed patient submissions |
| Worker Authentication | Handles healthcare-worker login and sessions |
| Worker Dashboard | Displays and manages patient submissions |
| Notes and Status Management | Supports internal notes and record-status updates |
| Database Layer | Manages persistent SQLite storage |

---

## Getting Started

You can run SwasthyaVaani in either of two ways:

- **Docker Compose:** Recommended for a consistent containerized setup.
- **Local Python Setup:** Useful for development and debugging.

### Prerequisites

For Docker deployment:
- Docker Desktop installed and running on Windows, or Docker Engine and Compose on Linux/macOS.

For local execution:
- Python 3.12 or later.
- Google Chrome or Microsoft Edge recommended.
- Microphone access for voice input.
- Internet access for optional external services and fallback audio.

---

## Docker Deployment

Docker Compose provides a convenient way to build and run the application.

### Step 1: Clone the repository
https://github.com/24WH1A05A8/swasthyavaani.git
```bash
git clone <YOUR_REPOSITORY_URL>
cd SwasthyaVaani
```

Replace the repository URL with your actual GitHub repository URL.

### Step 2: Configure environment variables

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Update the values in `.env` if required.

### Step 3: Build and start the application

```powershell
docker compose up --build
```

### Step 4: Open the application

Visit:

`http://localhost:8000`

### Useful Docker Commands

**Run in the background:**

```powershell
docker compose up -d --build
```

**View application logs:**

```powershell
docker compose logs -f
```

**Stop the application:**

```powershell
docker compose down
```

**Stop the application and remove its database volume:**

```powershell
docker compose down -v
```

> **Note:** Removing the Docker volume permanently deletes the persisted database data. Use this command only when you intentionally want to reset the application.

---

## Local Installation

### Step 1: Create a virtual environment

```powershell
python -m venv venv
```

### Step 2: Activate the environment

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use an appropriate execution policy for your development environment or activate the environment through Command Prompt.

### Step 3: Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Start the FastAPI server

```powershell
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### Step 5: Open the application

Visit:

`http://127.0.0.1:8000`

The local application uses `swasthya.db` by default unless another database location is specified through `DB_PATH`.

---

## Demo Experience

The application includes a guided Telugu demo conversation and fictional patient records to help demonstrate its workflow.

### Demo Capabilities

- Explore the patient registration flow.
- Select a supported language.
- Experience a sample symptom-intake conversation.
- Review how responses are organized into a summary.
- Explore the healthcare-worker dashboard.
- View sample patient records and management features.

The first application startup creates a demo healthcare-worker account and sample patient submissions when the database is empty.

Demo account details are configurable through `DEMO_EMAIL` and `DEMO_PASSWORD`. Credentials should be supplied through the runtime environment rather than published in the README.

> Use fictional information during demonstrations. Do not enter real patient information into an unsecured demo environment.

---

## Environment Configuration

The application supports environment-based configuration.

Copy `.env.example` to `.env` and configure the required values.

| Variable | Default | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | Not configured | Optional credential for AI-assisted summary organization |
| `ANTHROPIC_MODEL` | Application default | Model used for optional summary organization |
| `DB_PATH` | `swasthya.db` locally | SQLite database location |
| `DEMO_EMAIL` | Not published | Demo healthcare-worker email |
| `DEMO_PASSWORD` | Not published | Demo healthcare-worker password |
| `CONTACT_PHONE` | `+91 00000 00000` | Support contact number displayed in the application |
| `CONTACT_EMAIL` | Not configured | Optional support email |

**Important configuration notes:**
- The application can run without an Anthropic API key.
- AI-assisted summary organization is optional.
- Never commit `.env` files or API credentials to a public repository.
- Use secure, unique credentials outside demonstration environments.

---

## API Reference

SwasthyaVaani uses FastAPI to expose application functionality through REST API endpoints.

Interactive API documentation is available while the server is running.

| Resource | URL |
|---|---|
| Swagger UI | `http://localhost:8000/docs` |
| OpenAPI Schema | `http://localhost:8000/openapi.json` |

### Public Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/config` | Retrieves public contact configuration |
| `POST` | `/api/intake` | Processes a symptom-intake conversation turn |
| `POST` | `/api/summary` | Generates or organizes a symptom summary |
| `POST` | `/api/submit` | Saves a patient submission |
| `POST` | `/api/login` | Authenticates a healthcare worker |
| `GET` | `/api/tts` | Provides fallback spoken audio |

### Healthcare-Worker Endpoints

Worker endpoints require a valid session token in the request header.

```http
Authorization: Bearer <session-token>
```

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/stats` | Retrieves submission statistics |
| `GET` | `/api/submissions?q=&status=` | Searches and filters submissions |
| `GET` | `/api/submissions/{id}` | Retrieves an individual submission |
| `PATCH` | `/api/submissions/{id}/status` | Updates submission status |
| `POST` | `/api/submissions/{id}/notes` | Adds an internal worker note |

---

## Project Structure

```text
SwasthyaVaani/
│
├── main.py
│   └── FastAPI backend, application logic, database operations and API routes
│
├── static/
│   ├── index.html
│   │   └── Main application interface
│   │
│   ├── app.js
│   │   └── Patient workflow, voice controls and worker dashboard
│   │
│   └── style.css
│       └── Application styling and responsive layout
│
├── Dockerfile
│   └── Docker image configuration
│
├── docker-compose.yml
│   └── Application service and persistent volume configuration
│
├── requirements.txt
│   └── Python dependencies
│
├── .env.example
│   └── Environment variable template
│
└── swasthya.db
    └── Local SQLite database created at runtime
```

---

## Database and Data Persistence

SwasthyaVaani uses SQLite to store application data.

The database contains tables for:

- Healthcare-worker accounts.
- Worker authentication sessions.
- Patient submissions.
- Internal healthcare-worker notes.

### Database Features

- Creates the required database tables during application startup.
- Supports migration of older databases by adding the patient phone-number column when needed.
- Creates demo records when the database is empty.
- Stores patient submissions for later dashboard review.

### Docker Data Persistence

When using Docker Compose, the database is stored inside the named volume:

`swasthyavaani_data`

The database file is located at:

`/app/data/swasthya.db`

This allows application data to persist when the container is stopped or recreated.

---

## Voice Interaction

Voice interaction is an important part of SwasthyaVaani's accessibility-focused design.

### Speech Recognition

The browser's Web Speech API is used where supported to convert spoken patient responses into text.

### Speech Output

The application uses browser speech synthesis to read questions and responses aloud. If a suitable browser voice is unavailable, the application can request fallback audio from the backend.

### Voice Requirements

- Microphone permission must be enabled.
- A compatible browser is required.
- Available voices depend on the operating system and installed language support.
- Network access may be required for fallback audio.

Patients can continue using the application through text input when voice features are unavailable.

---

## Privacy and Safety

SwasthyaVaani is designed as a patient-information collection tool, not a clinical decision-making system.

### Current Safeguards

- Patient consent is required before submission.
- API credentials are handled by the backend rather than exposed in frontend code.
- Patient information is stored in SQLite.
- Audio recordings are not stored by the application.
- Healthcare-worker endpoints use authentication.
- Passwords are stored as password hashes.
- Urgent-symptom warnings use keyword-based screening and are not clinically validated.

### Important Limitations

The current prototype should not be used to store sensitive production patient data without further security and operational improvements.

Before production deployment, the application requires appropriate review and implementation of:

- Encryption in transit and at rest.
- Strong authentication and access controls.
- Secure session management and token expiration.
- Audit logging.
- Data retention and deletion policies.
- Database backup and recovery procedures.
- Rate limiting and security testing.
- Privacy and applicable healthcare-data compliance review.
- Clinical review of symptom questions and urgent-warning logic.

An urgent-symptom warning is not a substitute for professional medical assessment. Patients experiencing a medical emergency should contact local emergency services immediately.

---

## Limitations and Future Improvements

SwasthyaVaani is a prototype that can be extended through further development and validation.

Potential future improvements include:

1. **Expanded Language Coverage:** Improve translations and speech support through native-language review.
2. **Improved Voice Experience:** Add more reliable speech recognition and language-specific voice options.
3. **Clinical Review:** Have qualified healthcare professionals review symptom questions and safety messaging.
4. **Enhanced Security:** Introduce stronger authentication, encryption, auditing, and data-management controls.
5. **Scalable Storage:** Evaluate a production-grade database for larger deployments.
6. **Healthcare Integration:** Explore secure integration with existing healthcare information systems.
7. **Accessibility Improvements:** Improve usability for people with limited digital literacy or accessibility needs.
8. **Deployment Readiness:** Add monitoring, backups, automated testing, and operational documentation.

These are potential development directions, not claims that the features are already implemented.

---

## Troubleshooting

### Docker command is not recognized

If PowerShell displays:

```text
docker : The term 'docker' is not recognized
```

Install Docker Desktop, start it, and reopen PowerShell.

Verify the installation:

```powershell
docker --version
docker compose version
```

Then run:

```powershell
docker compose up --build
```

### Docker container cannot start

Try:

```powershell
docker compose down
docker compose up --build
```

To inspect logs:

```powershell
docker compose logs -f
```

### Microphone is not working

- Allow microphone access in the browser.
- Check Windows microphone privacy settings.
- Confirm that the correct microphone is selected.
- Reload the application.
- Try Chrome or Edge.
- Use text input if speech recognition is unavailable.

### Login fails

- Verify the configured demo email and password.
- Check application logs for authentication errors.
- Confirm that the database is accessible.

Reset the Docker database only if existing demo data can be discarded:

```powershell
docker compose down -v
docker compose up --build
```

### AI-assisted summary is unavailable

- Verify that `ANTHROPIC_API_KEY` is configured.
- Check backend logs for API errors.
- Confirm network connectivity.
- Verify the configured model name.

The application can continue using its built-in rule-based summary functionality when the optional AI service is unavailable.

---

## Project Summary

**SwasthyaVaani – Your Health, Your Language** aims to simplify the collection of patient-reported health information through multilingual, voice-first interaction.

By combining structured symptom intake, accessible communication, persistent record management, and a healthcare-worker dashboard, the project provides a foundation for improving how patient concerns are collected and organized.

**The central goal is simple: make it easier for patients to communicate their health concerns in a language they understand, while helping healthcare workers review the information in a structured format.**
