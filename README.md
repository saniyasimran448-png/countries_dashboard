# 🌍 Countries Data Dashboard

## 📌 Project Overview
This project fetches country data from REST Countries API,
stores it in SQLite database, and displays it using Flask dashboard.

## 🚀 Features
- Fetch live country data
- Store in SQLite
- REST API endpoints
- Interactive dashboard (Charts + Table)
- Dockerized deployment

## 🛠 Technologies Used
- Python
- Flask
- SQLite
- REST Countries API
- Bootstrap
- Chart.js
- Docker

## 📂 Project Structure
app.py
utils.py
requirements.txt
Dockerfile

## 🔌 API Endpoints
GET /
GET /countries
GET /countries/<name>
GET /dashboard

## 🐳 Docker Deployment
docker build -t countries-app .
docker run -p 5000:5000 countries-app

