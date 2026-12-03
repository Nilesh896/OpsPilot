# TransVigil
### Transaction Vigilance & Intelligence Platform

TransVigil is an intelligent financial operations platform designed to help analysts investigate suspicious transactions, assess potential financial risks, and manage investigation workflows through a centralized dashboard.

## Problem Statement

Financial transaction monitoring involves reviewing large volumes of transactions to identify potentially suspicious activities. Manual investigation can be time-consuming and makes it difficult to prioritize transactions that need attention.

TransVigil aims to simplify this process through rule-based risk assessment, transaction investigation, and centralized case management.

## Key Features

- **Transaction Dashboard:** View transaction statistics and transaction type distribution.
- **Transaction Explorer:** Search, filter, and navigate through transactions.
- **Risk Investigation:** Evaluate transactions using configurable risk rules.
- **Risk Scoring:** Assign risk scores and categorize transactions into Low, Medium, and High risk levels.
- **Investigation History:** Maintain a record of previous investigations.
- **Status Management:** Track investigations through Pending, Reviewed, Escalated, and Resolved statuses.
- **Authentication:** Secure login using JWT-based authentication.
- **Role-Based Access Control:** Designed for Analyst, Manager, and Admin roles.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js, Vite |
| Backend | Python, FastAPI |
| Database | SQLite |
| Authentication | JWT, Argon2 |
| Data Processing | Pandas |
| Dataset | PaySim |

## Project Architecture

```text
User
  |
  v
React Dashboard
  |
  v
FastAPI Backend
  |
  +------ Authentication
  |
  +------ Risk Investigation Engine
  |
  +------ Transaction Management
  |
  v
SQLite Database
  |
  v
Investigation Results
```

## Dataset

TransVigil currently uses the PaySim synthetic mobile-money transaction dataset.

Dataset characteristics:
- 6,362,620 transactions
- 8,213 fraud-labelled transactions
- 11 selected transaction fields

**Important:** PaySim is a synthetic dataset. Its fraud labels are used for evaluation and are not treated as real-world transaction evidence. Risk scores indicate investigation priority, not confirmed fraud.

## Project Structure

```text
TransVigil/
├── backend/
│   ├── auth.py
│   ├── main.py
│   ├── risk_engine.py
│   └── create_admin.py
├── frontend/
│   └── src/
│       ├── App.jsx
│       └── App.css
├── scripts/
│   └── import_dataset.py
├── data/
├── .gitignore
└── README.md
```

## Current Development Status

- [x] React dashboard
- [x] FastAPI backend
- [x] PaySim dataset integration
- [x] Transaction explorer
- [x] Rule-based risk investigation
- [x] Investigation history
- [x] Investigation status management
- [x] JWT authentication
- [ ] Complete role-based access control
- [ ] Gemini AI integration
- [ ] Final deployment

## Future Scope

- AI-assisted natural-language investigation
- Automated investigation summaries
- Advanced risk analytics
- Role-specific dashboard permissions
- Deployment for accessible demonstrations

## Disclaimer

TransVigil is a hackathon project developed for educational and demonstration purposes. Its risk assessment results are indicative and should not be considered definitive fraud determinations.

---

**Built with Python, React, FastAPI and SQLite.**