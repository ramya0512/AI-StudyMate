# 🌸 AI StudyMate – Smart AI-Powered Learning Platform

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-Web_Framework-black?style=for-the-badge&logo=flask" />
  <img src="https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite" />
  <img src="https://img.shields.io/badge/AI-Gemini-8E75B2?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Deployment-Render-46E3B7?style=for-the-badge&logo=render" />
</p>

<p align="center">
  <b>✨ Learn Smarter. Stay Organized. Achieve More. ✨</b>
</p>

---

## 🌐 Live Demo

<p align="center">
  🚀 <b>Experience AI StudyMate Live!</b>
</p>

- **Live Website:** https://ai-studymate-ps26.onrender.com
- **GitHub Repository:** https://github.com/ramya0512/AI-StudyMate

---

## 📌 About the Project

AI StudyMate is an AI-powered smart learning platform designed to improve the way students organize, understand, and manage their academic activities.

The platform provides a centralized learning environment where students can manage their subjects, organize syllabus topics, upload study materials, set daily learning goals, and receive AI-powered academic assistance.

By integrating Artificial Intelligence with web technologies, AI StudyMate aims to make learning more interactive, organized, and personalized.

**Main Vision:** To help students study smarter, manage their academic activities efficiently, and improve their learning experience with AI.

---

## 🎯 Project Objectives

- Provide a centralized platform for student learning.
- Simplify subject and syllabus management.
- Support students through AI-powered study assistance.
- Generate AI-based quizzes and topic summaries.
- Help students organize their daily learning goals.
- Provide personalized study recommendations.
- Make study materials easily accessible.
- Encourage consistent and effective learning habits.

---

# 🧩 Modules and Features

## Module 1 – User Authentication

Provides account access and student authentication.

**Features:**
- Student Registration
- Student Login
- User Authentication
- Session Management
- Logout Functionality

## Module 2 – Student Dashboard

Provides a centralized interface for accessing learning activities.

**Features:**
- Personalized Student Dashboard
- Learning Feature Navigation
- Subject Overview
- Academic Activity Access
- Dashboard Navigation

## Module 3 – Student Profile Management

Allows students to manage their personal learning profile.

**Features:**
- Student Profile Page
- Profile Information
- Personal Details Management

## Module 4 – Subject Management

Organizes academic subjects in one place.

**Subjects Included:**

1. Probability and Number Theory
2. Theory of Computation
3. Web Technologies
4. Operating Systems
5. Computer Networks

**Features:**
- Subject Listing
- Subject-wise Organization
- Subject Selection
- Subject-based Learning Navigation

## Module 5 – Syllabus and Topic Management

Helps students organize and track their syllabus completion.

**Features:**
- Subject-wise Syllabus Topics
- Topic Organization
- Topic Descriptions
- Learning Status Management
- Pending Topics
- In Progress Topics
- Completed Topics

**Topic Status Categories:**

| Status | Description |
|---|---|
| Pending | Topics not yet started |
| In Progress | Topics currently being studied |
| Completed | Topics successfully completed |

## Module 6 – AI Study Assistant

Provides AI-powered academic assistance to support student learning.

**Features:**
- AI-Powered Study Assistance
- Academic Doubt Support
- Topic-based Learning Assistance
- Interactive AI Support
- Concept Understanding Assistance

## Module 7 – AI Quiz Generation

Helps students practice and evaluate their understanding.

**Features:**
- AI-Based Quiz Generation
- Interactive Quiz Interface
- Questions and Answer Options
- Quiz Submission
- Quiz Result Page
- Learning Practice

## Module 8 – AI Topic Summarization

Helps students understand topics through simplified AI-generated summaries.

**Features:**
- AI-Generated Topic Summaries
- Topic-based Content Summarization
- Simplified Learning Content
- Quick Revision Support

## Module 9 – Learning Goals and Study Planning

Helps students organize their academic activities and maintain a consistent study routine.

**Features:**
- Learning Goals Management
- Daily Learning Goals
- Study Planning
- Goal Organization
- Study Activity Planning

## Module 10 – Study Materials Management

Provides a dedicated space for organizing study resources.

**Features:**
- Study Material Upload
- File Information Management
- Original Filename Storage
- Subject-wise Material Organization
- Uploaded Material Management

## Module 11 – AI Study Recommendations

Supports students with AI-based learning suggestions.

**Features:**
- AI-Based Study Recommendations
- Personalized Study Suggestions
- Topic-based Recommendations
- Learning Improvement Guidance

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.13 | Backend Programming |
| Flask | Web Application Framework |
| SQLite | Database Management |
| HTML5 | Frontend Structure |
| CSS3 | User Interface Design |
| JavaScript | Frontend Interactions |
| Google Gemini API | AI Integration |
| Git | Version Control |
| GitHub | Source Code Management |
| Render | Cloud Deployment |

---

## 🗄️ Database Management

AI StudyMate uses SQLite for storing and managing application data.

**Database Files:**
- `ai_studymate.db` – Main application database.
- `ai_studymate_backup.db` – Local database backup.

**Database Management Features:**
- Student Information Storage
- Subject Management
- Syllabus Topic Storage
- Learning Status Management
- Study Materials Information
- Database Table Initialization
- Database Schema Updates

---

## 📂 Project Structure

```text
AI-StudyMate/
│
├── models/
│   └── __init__.py
│
├── static/
│   ├── css/
│   ├── images/
│   ├── js/
│   └── uploads/
│
├── templates/
│   ├── ai_quiz.html
│   ├── ai_study_assistant.html
│   ├── ai_summary.html
│   ├── dashboard.html
│   ├── index.html
│   ├── learning_goals.html
│   ├── login.html
│   ├── profile.html
│   ├── quiz_result.html
│   ├── recommendations.html
│   ├── register.html
│   ├── study_materials.html
│   ├── subject_topics.html
│   └── subjects.html
│
├── utils/
│   ├── __init__.py
│   ├── ai_study.py
│   └── database.py
│
├── .env
├── .gitignore
├── ai_studymate_backup.db
├── ai_studymate.db
├── app.py
├── config.py
├── nano_test_gemini.py
├── requirements.txt
├── test_gemini.py
└── README.md
```

---

## ⚙️ Installation and Setup

Follow these steps to run AI StudyMate locally.

### Step 1 – Clone the Repository

```bash
git clone https://github.com/ramya0512/AI-StudyMate.git
```

### Step 2 – Navigate to the Project Folder

```bash
cd AI-StudyMate
```

### Step 3 – Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4 – Activate the Virtual Environment

**Windows PowerShell:**

```bash
venv\Scripts\Activate
```

### Step 5 – Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6 – Configure Environment Variables

Create a `.env` file locally and configure the required environment variables, including the Gemini API key if required by the application.

Never publish API keys or passwords in GitHub.

### Step 7 – Run the Application

```bash
python app.py
```

### Step 8 – Open in Browser

```text
http://127.0.0.1:5000
```

---

## 🗓️ Development Journey

**Development Timeline: Thursday Evening – Monday**

A five-day development journey from initial project setup to successful cloud deployment.

| Day | Development Activities |
|---|---|
| Day 1 – Thursday Evening | Project initialization, Flask configuration, virtual environment setup, SQLite database setup, student registration, login and initial dashboard |
| Day 2 – Friday | Subject management, syllabus organization, topic management, student profile and learning page development |
| Day 3 – Saturday | Gemini AI integration, AI Study Assistant, AI Quiz, AI Summary and AI Study Recommendations |
| Day 4 – Sunday | Learning Goals, Study Materials, frontend and backend integration, database verification, testing and bug fixing |
| Day 5 – Monday | GitHub updates, dependency configuration, Render deployment, live website testing and deployment verification |

### 🚀 Deployment Achievement

- Successfully connected the project to GitHub.
- Managed source code using Git.
- Updated application dependencies.
- Configured Flask deployment.
- Deployed the application using Render.
- Verified the live website.

<blockquote>
  🎉 AI StudyMate is successfully deployed and accessible online!
</blockquote>

---

## 🔮 Future Enhancements

The following features are considered for future development:

- Advanced Machine Learning Integration
- Student Performance Prediction
- Intelligent Learning Analytics
- Weak Topic Identification
- Advanced Progress Visualization
- Personalized Learning Paths
- Smart Revision Scheduling
- Adaptive Learning Recommendations
- Academic Performance Reports

---

## 🔐 Security and Best Practices

- Keep API keys inside environment variables.
- Do not commit `.env` files.
- Keep database backups safe.
- Use `.gitignore` for local development files.
- Protect student information.
- Use secure authentication practices.

---

## 👩‍💻 Developer

<p align="center">
  <b>Ramya Devi P</b>
  <br/>
  Aspiring Full Stack Developer | Python Developer | AI Engineer
  <br/><br/>
  <a href="https://github.com/ramya0512">
    <img src="https://img.shields.io/badge/GitHub-ramya0512-181717?style=for-the-badge&logo=github" />
  </a>
</p>

---

## 💗 Project Motivation

AI StudyMate was developed with the vision of transforming traditional studying into a smarter, more organized, and interactive learning experience.

This project represents a hands-on development journey involving Python programming, Flask web development, database management, frontend technologies, AI integration, and cloud deployment.

From the first line of code to the live deployment, every step contributed to building a practical student-focused learning platform.

<p align="center">
  <h3 align="center">🌸 Learn Smart. Stay Consistent. Grow Beyond Limits. 🌸</h3>
</p>

---

<p align="center">
  ⭐ If you find AI StudyMate interesting, don't forget to give this repository a star!
</p>
