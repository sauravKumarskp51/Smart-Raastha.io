# Smart Raastha

Bangalore smart navigation with **ML route optimization**, **WebSocket live dashboard**, and **local Qwen AI** explanations.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Server | Python `http.server` (port 5000) + WebSocket (port 5001) |
| Frontend | HTML, CSS |
| Routing | Basic ML model (weighted graph + Dijkstra) |
| AI | Qwen2.5-0.5B-Instruct (local, with fallback) |

**Theme:** Blue + Neon

## Features

- **Landing page** — Smart Raastha branding, road features, navbar (Home, Drive, Dashboard, AI, ML)
- **Click to Drive** — Select From / To in Bangalore; ML finds best route; Qwen explains clearly
- **User Dashboard** — WebSocket live logs and quick route planning

## Project Structure

```
Smart_Raastha/
├── app.py                 # Python server
├── requirements.txt
├── ml/route_model.py      # Bangalore route ML
├── ai/qwen_explainer.py   # Local Qwen LLM
├── templates/             # HTML pages
└── static/                # CSS + JS
```

## Setup

1. Open terminal in this folder:

```bash
cd Smart_Raastha
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the server:

```bash
python app.py
```

4. Open in browser:

**http://127.0.0.1:5000**

## Pages

| URL | Page |
|-----|------|
| `/` | Landing page |
| `/drive` | From → To form (ML + Qwen) |
| `/dashboard` | WebSocket user dashboard |

## Bangalore Locations

MG Road, Koramangala, Indiranagar, Whitefield, Electronic City, Jayanagar, Hebbal, Marathahalli, BTM Layout, Yelahanka, Majestic, Silk Board, Airport Road, HSR Layout, Malleshwaram

## Qwen AI Note

On first run, Qwen downloads in the background (~500MB). Until ready, the app uses a smart fallback explanation. Check status on the Dashboard.

## Local Only

This project is for local use. No GitHub setup included.

Smart Raastha — AI-Powered Bangalore Navigation System

I built Smart Raastha, an AI-assisted smart navigation platform for Bangalore that combines:

Machine Learning route optimization
Real-time WebSocket traffic updates
A local LLM-powered explanation engine
Custom Python backend infrastructure without Flask

Unlike a basic chatbot wrapper, the LLM was integrated as a decision-explanation system inside a live route optimization pipeline.

Core Problem Solved

Traditional navigation systems provide routes, but they do not explain why a route is recommended in a human-friendly way.

I designed Smart Raastha to:

predict optimal routes using ML scoring,
stream live updates through WebSockets,
and use an LLM to convert structured traffic data into concise driving guidance.

This made the system more interpretable and user-friendly.


Where the LLM Is Actually Used
ai/qwen_explainer.py
