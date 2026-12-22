# Student Management System

## Project Description
A web application developed using Python Flask to manage student information.

## Features
- Add student details
- View student records
- Edit student details
- Delete student records
- Attendance management
- Marks management
- Individual student average calculation

## Technologies Used
- Python
- Flask
- SQLite
- HTML
- CSS
- Bootstrap
- Git and GitHub
- Docker
- Docker Compose

## How to Run Locally

1. Install Python.
2. Install dependencies:

   `pip install -r requirements.txt`

3. Run the application:

   `python app.py`

4. Open your browser and visit:

   `http://localhost:5000`

## Docker Deployment

### Prerequisites
- Docker Desktop
- Docker Compose

### Build and Start the Application

Run the following command:

`docker compose up --build -d`

### Access the Application

Open your browser and visit:

`http://localhost:5000`

### Check Container Status

`docker compose ps`

### View Application Logs

`docker compose logs`

### Stop the Application

`docker compose down`

## Docker Configuration

- Dockerfile is used to build the application image.
- Docker Compose manages the application container.
- Docker volume `student_data` provides database persistence.
- Docker network enables container communication.
- Health check monitors application availability.

## Database Persistence

The SQLite database is stored in a Docker named volume mounted at `/app/instance`.

The database remains available when the container is stopped and recreated, provided the volume is not deleted.

**Note:** Avoid using `docker compose down -v` if you want to preserve the database.