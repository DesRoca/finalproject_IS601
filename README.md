**# IS601 Final Project: Develop an Advanced Feature and Finalize the Application**

**## Objective**

This assignment focuses on integrating a new feature into a web application that leverages FastAPI for backend development and SQLAlchemy for database management. I integrated a User Profile & Password Change feature into the existing FastAPI web application. The goal is to allow authenticated users to view and update their profile information, including their username and email, as well as securely change their passwords. This feature includes backend API endpoints, frontend functionality, password validation, automated testing, and CI/CD integration.

**## My Github Repository**

[https://github.com/DesRoca/finalproject_IS601](https://github.com/DesRoca/finalproject_IS601)

**## My Github Actions Workflow**

[https://github.com/DesRoca/finalproject_IS601/actions](https://github.com/DesRoca/finalproject_IS601/actions)

**## My DockerHub Image**

[https://hub.docker.com/layers/desroca/601_module9/30aec4d9fc0bcefdec251568c72c4fdbfc575bf4/images/sha256-6784b445c32d7f5357020426920b0c27e4d3f0cc3a1af5fb03fd828e469aadc9](https://hub.docker.com/layers/desroca/601_module9/30aec4d9fc0bcefdec251568c72c4fdbfc575bf4/images/sha256-6784b445c32d7f5357020426920b0c27e4d3f0cc3a1af5fb03fd828e469aadc9)

**# Instructions**

**## Running the Application Locally**

**### Prerequisites**

- Python 3.12
- PostgreSQL
- Docker Desktop
- Git

1. Clone the repository

```bash
git clone https://github.com/DesRoca/finalproject_IS601
cd finalproject_IS601
```

2. Create and activate a virtual environment

```bash
python3.12 -m venv venv
source venv/bin/activate
```

3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

4. Run the application using Docker Compose

docker compose up --build

This command builds the application image if needed and starts the application and its required services, including PostgreSQL

The application will be available at:

- Front-End: [http://localhost:8000](http://localhost:8000)
- Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- pgAdmin: [http://localhost:5050](http://localhost:5050)

To stop the application, run this command in your terminal:

docker compose down

**## Running Tests Locally**

Run the complete test suite:

```bash
pytest
```

Run tests with coverage:

```bash
pytest --cov=app --cov-report=term-missing
```

**### Playwright End-to-End Tests**

Run the Playwright end-to-end tests:

```bash
pytest tests/e2e/ -v
```

**## Docker Hub**

https://hub.docker.com/r/desroca/601_module9

Pull the latest image using:

```bash
docker pull desroca/601_module9:latest
```