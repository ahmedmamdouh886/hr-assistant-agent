# 🤖 HR Recruiting Agent

An intelligent, AI-powered HR recruiting system that automates the entire recruiting workflow from job description creation to interview invitation generation using LangGraph, LangChain, and advanced RAG (Retrieval-Augmented Generation) technology for Reviewing Resume. We are using LangSmith for monitoring whole flow.

## 🎯 Overview

The HR Recruiting Agent is a comprehensive solution that streamlines the hiring process through intelligent automation. It combines the power of LangGraph for workflow orchestration, configurable open weight model for natural language processing, and advanced RAG systems for candidate matching.

### Key Features

- 🤖 **Automated Workflow**: Complete end-to-end recruiting process automation.
- 📝 **AI-Generated Job Descriptions**: Intelligent job description creation with company context.
- 🔍 **Smart Resume Analysis**: RAG-powered candidate matching and evaluation.
- 📧 **Automated Email Communication**: AI-driven email generation and sending.
- 🎯 **Human-in-the-Loop**: Strategic intervention points for human oversight.
- 📊 **Real-time Monitoring**: Live workflow tracking and status updates using LangSmith.

## 🏗️ System Architecture

### Core Components

```
HRRecruitingAgent/
├── domain/                                  # Organized-by-feature file structure. This directory should contain system business logic, DB logic, and any logic that doesn't relate to the AI agent.
│   │─── application/                        # Job applications applied by candidates.
│   │─── job/                                # Jobs.
│   │─── timeSlots/                          # Time slots to select from, used for scheduling and sending interview invitation.
├── agent/
│   ├── graph/                               # Graph components.
│   │   ├── consts.py                        # Constants.
│   │   ├── jobGraph.py                      # Job graph orchestrator.
│   │   ├── jobGraphInfo.py                  # Graph information containing definition of nodes and edges.
│   │   ├── parentGraph.py                   # A graph orchestrator abstract class for eliminating duplicates.
│   │   ├── parentGraphInfo.py               # A graph info interface.
│   │   ├── resumeEvaluationGraph.py         # Resume evaluation graph orchestrator.
│   │   ├── resumeEvaluationGraphInfo.py     # Resume evaluation graph information containing definition of nodes and edges.
│   │   ├── routers.py                       # Graph routers logic.
│   │   ├── state.py                         # Graph state.
│   │   ├── tools.py                         # LLM Tools.
│   ├── system_init.py                       # System init to run on boot.
│   ├── agent.py                             # Agent client. 
│   ├── llm/                                 # Large language model communication.
│   │   ├── models/                          # Pydantic models.
│   │   │   ├── CandidateSummary.py          # Pydantic model for candidates.
│   │   │   ├── JobListing.py                # Pydantic model for job.
│   │   ├── utils                            # Utilities.
│   │   │   ├── RecruitingManager.py         # Used for managing LLM requests.
│   │   ├── prompts.py                       # LLM system prompts, you can tweak them to get the proper output.
│   │   ├── rag.py                           # RAG pipeline.
│   ├── agent.py                             # Still under development.
│   ├── system_init.py                       # System initialization functionalities such as creating DB schema, populating available time slots, and job application after the job creation workflow is done.
├── companyinfo.txt                          # Company context.
└── pyproject.toml                           # Python dependencies.
```

### Technology Stack

- **Backend**: Python, LangGraph, LangChain.
- **AI/ML**: Ollama, FAISS vector database
- **Database**: Sqlite.

## 🔄 HR Workflow Process

The system implements a sophisticated workflow using LangGraph with the following stages:


### 🔄 Job Posting Workflow Process

### 1. Job Description Creation
- **Input**: Position title.
- **Process**: AI generates comprehensive job description using company context.
- **Output**: Structured job description with requirements and responsibilities.
- **Human Intervention**: Approval/rejection with feedback loop.

### 2. Job Posting
- **Process**: Converts JD to structured job posting data.
- **Database**: Stores job in Sqlite.



### 🔄 Resume Evaluation Workflow Process

### 1. Resume Analysis & Candidate Selection

- **Input**: A job id.
- **RAG Pipeline**: Downloads and processes candidate resumes for the given job id.
- **Vector Search**: Uses FAISS for semantic similarity matching.
- **AI Evaluation**: Configurable LLM AI analyzes candidates against job requirements using RAG based flows.
- **Human Intervention**: Selecting a candidate from the suggested candidates.
- **Output**: Ranked candidate summary with contact information.

### 2. Schedule interview
- **Process**: Listing all available date and time slots.
- **Human Intervention**: Let the user select a suitable date and time slot to schedule interview.

### 3. Email Communication
- **Automated Emails**: AI-generated professional communication.
- **SMTP Integration**: Gmail-based email delivery.
- **Tracking**: Email status monitoring, still under development.

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- uv package manager.
- Docker (Still under development).
- Gmail credentials for email functionality.

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/HRRecruitingAgent.git
   cd hr-assistant-agent
   ```

2. **Install Python dependencies**
   ```bash
   uv sync
   ```

3. **Set up environment variables**
   ```bash
   # Create .env file
   echo "EMAIL_USER=your-email@gmail.com" >> .env
   echo "EMAIL_PASSWORD=your-app-password" >> .env
   echo "LANGSMITH_TRACING=true" >> .env
   echo "LANGSMITH_ENDPOINT=https://api.smith.langchain.com" >> .env
   echo "LANGSMITH_API_KEY=langsmith-api-key" >> .env
   echo "LANGSMITH_PROJECT=langsmith-project-name" >> .env
   ```

4. **Run the application**
   ```bash
   Still under development...
   ```

### Docker Deployment
```bash
Still under development...
```

## 📊 Graph Workflow
The system uses LangGraph to orchestrate the recruiting workflow with intelligent routing and human intervention points:

### 📊 Job Graph Workflow

```mermaid
graph TD
    A[Start] --> B[Get Position]
    B --> C[Make JD]
    C --> D{JD Approved?}
    D -->|No| E[JD Suggestions]
    E --> C
    D -->|Yes| F[Create Job Posting]
    F --> G[Post Job]
    G --> S[End]
```

### 📊 Resume Evaluation Graph Workflow

```mermaid
graph TD
    A[Start] --> B[Review resume]
    B --> C[Select candidate]
    C --> D[Schedule interview]
    D --> E[Gmail agent]
    E --> F{Tool calling?}
    F --> |Yes| G[Send email]
    F --> |No| H[End]
    G --> H[End]
```

## 🔧 Configuration

### Database Configuration

The system uses Sqlite for data persistence:

- **Jobs Table**: Stores job postings and metadata.
- **Applications Table**: Manages candidate applications and resume URLs.
- **time_slots Table**: Available date and time for scheduling interview.
- **Vector Storage**: FAISS index for resume similarity search.

### Features
- **Job Listings**: Browse available positions
- **Application System**: Submit applications with resume upload
- **Responsive Design**: Mobile-friendly interface
- **Real-time Updates**: Live job posting updates

## 📈 Performance & Scalability

### Optimization Features
- **Vector Caching**: FAISS index persistence for fast resume matching
- **Async Processing**: Non-blocking workflow execution
- **Memory Management**: Efficient document processing and cleanup
- **Error Handling**: Robust error recovery and logging

### Monitoring
- **Workflow Tracking**: Real-time status updates
- **Performance Metrics**: Processing time and success rates
- **Error Logging**: Comprehensive error tracking and debugging

## 🧪 Testing

### Unit Tests
```bash
Still under development...
```

### Integration Tests
```bash
# Test workflow end-to-end
Still under development...
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🔮 Roadmap

### Upcoming Features
- [ ] Candidate evaluation score.
- [ ] Candidate gaps.
- [ ] Advanced analytics dashboard.
- [ ] Integration with popular ATS systems
- [ ] Mobile application
- [ ] Advanced candidate scoring algorithms.
- [ ] Role-based access control.

### Upcoming Performance Improvements
- [ ] Distributed processing for large resume volumes
- [ ] Advanced caching strategies
- [ ] Real-time collaboration features
- [ ] Enhanced error recovery mechanisms
- [ ] Retry mechanism for reliability/availability.

