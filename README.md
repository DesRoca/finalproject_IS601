# IS601 Module 14: Assignment-Complete BREAD Functionality for Calculations

## Objective
Implement BREAD (Browse, Read, Edit, Add, Delete) endpoints for calculations. The goal is to handle calculation data (such as operations and operands) for a user, ensuring proper backend and front-end functionality, with testing and CI/CD integration.

## My Github Repository
https://github.com/DesRoca/module14_assignment

## My Github Actions Workflow
https://github.com/DesRoca/module14_assignment/actions

## My DockerHub Image
https://hub.docker.com/r/desroca/601_module9

# Instructions

## Running the Application Locally

### Prerequisites
- Python 3.12
- PostgreSQL
- Docker Desktop
- Git

1. Clone the repository

```bash
git clone https://github.com/DesRoca/module14_assignment.git
cd module14_assignment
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

4. Configure the database

Configure the PostgreSQL connection using the `DATABASE_URL` environment variable. Make sure PostgreSQL is running and the appropriate database has been created.

5. Run the application

```bash
uvicorn app.main:app --reload
```

The application will be available at:
- Front-End: http://localhost:8000
- Swagger UI: http://localhost:8000/docs

## Running Tests Locally

Run the complete test suite:

```bash
pytest
```

Run tests with coverage:

```bash
pytest --cov=app --cov-report=term-missing
```

### Playwright End-to-End Tests

Run the Playwright calculation tests:

```bash
pytest tests/e2e/test_playwright_calculator.py -v
```

## Docker Hub

### Docker Hub Repository:
https://hub.docker.com/r/desroca/601_module9

Pull the latest image using:

```bash
docker pull desroca/601_module9:latest
```