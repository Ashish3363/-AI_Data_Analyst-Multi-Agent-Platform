# AI Data Analyst: Multi-Agent Platform 🤖📊

The **AI Data Analyst** is a premium, full-stack platform designed to automate the entire data science workflow. Simply upload a CSV, and our specialized multi-agent pipeline takes care of cleaning, exploratory analysis, insight generation, and high-end visualization—all in real-time.

---

## ✨ Key Features

### 1. 🛠️ Intelligent Multi-Agent Pipeline
A sequential pipeline where four distinct agents collaborate to deliver deep data understanding:
- **Data Cleaner Agent**: Performs automated deduplication, intelligent null-value filling (mean/mode), and outlier clipping.
- **EDA Agent**: Calculates comprehensive summary statistics, correlation matrices, skewness, and unique value distributions.
- **Insight Agent**: A dual-engine system that uses **OpenAI GPT-3.5/4** (if configured) or a **rich rule-based engine** to provide human-readable, actionable insights.
- **Visualization Agent**: Automatically selects the best visual representations (Heatmaps, Scatter plots, Pie charts, etc.) using **Plotly.js**.

### 2. ⚡ Real-Time Streaming (SSE)
Witness the analysis as it happens. The platform uses **Server-Sent Events (SSE)** to stream live logs from each agent directly to the frontend "Activity Log," providing full transparency into the pipeline's logic.

### 3. 📈 Interactive Data Dashboard
A high-performance dashboard featuring:
- **Dynamic Charts**: Interactive Plotly visualizations for categorical and numeric distributions.
- **Correlation Heatmaps**: Quickly identify relationships between variables.
- **AI Insight Panel**: Strategic takeaways and recommendations based on the data profile.

### 4. 🔗 Modern Architecture
Built with performance and scalability in mind:
- **Backend**: FastAPI (Python) for asynchronous performance and easy LLM integration.
- **Frontend**: Next.js 15 (React 19) with a premium, glassmorphic dark-mode UI.
- **Database**: MongoDB for flexible metadata and dataset storage.

---

## 🏗️ Technical Architecture

```mermaid
graph TD
    User((User)) -->|Upload CSV| FE[Next.js Frontend]
    FE -->|POST /api/upload| BE[FastAPI Backend]
    BE -->|Store Metadata| DB[(MongoDB)]
    BE -->|Triggers| Orch[Orchestrator]
    
    subgraph Agent Pipeline
        Orch -->|1| CA[Cleaner Agent]
        CA -->|2| EA[EDA Agent]
        EA -->|3| IA[Insight Agent]
        IA -->|4| VA[Visualization Agent]
    end
    
    Orch -->|SSE Stream| FE
    VA -->|Final Results| DB
    FE -->|Fetch Results| BE
```

---

## 🚀 Installation & Setup

### Prerequisites
- **Python 3.10+**
- **Node.js 18+**
- **MongoDB** (Running on `localhost:27017`)

### 1. Clone & Environment
```bash
git clone <repository-url>
cd ai-data-analyst-platform
```

Create a `.env` in the `backend/` directory:
```env
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=ai_data_analyst
OPENAI_API_KEY=sk-... # (Optional: For LLM-powered insights)
```

### 2. Start the Backend
```bash
cd backend
# Windows
.\venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Start the Frontend
```bash
cd frontend
npm install
npm run dev
```

The application will be available at **[http://localhost:3000](http://localhost:3000)**.

---

## 📖 Usage Guide

1. **Upload**: Drop your CSV file into the home page upload zone.
2. **Launch**: Click "Run Analysis" to trigger the multi-agent orchestrator.
3. **Monitor**: Follow the real-time agent logs in the activity terminal.
4. **Explore**: Navigate the dashboard to review AI insights and interactive visualizations.

---

## 🛠️ Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── agents/      # Specific logic for Cleaner, EDA, Insight, Viz
│   │   ├── controllers/ # API endpoints (FastAPI)
│   │   ├── services/    # Pipeline Orchestrator & SSE logic
│   │   └── database/    # MongoDB connection
│   └── main.py          # Entry point
└── frontend/
    ├── app/             # Next.js App Router (Upload & Dashboard pages)
    ├── components/      # UI: Progress trackers, Charts, SSE Log Terminal
    └── services/        # API client layer
```

---

## 🤝 Contribution

Contributions are welcome! Please feel free to submit a Pull Request.

---

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

