import pytest
import time
from fastapi.testclient import TestClient
from main import app, get_current_user

# 1. Override the authentication dependency so tests can bypass the login
def override_get_current_user():
    return "test_admin_user"

app.dependency_overrides[get_current_user] = override_get_current_user

# 2. Initialize the TestClient
client = TestClient(app)

def test_api_root_and_pagination():
    """Test if the main patients endpoint is awake and pagination works."""
    response = client.get("/patients/?skip=0&limit=5")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) <= 5  

def test_get_single_patient():
    """Test retrieving a specific patient's profile."""
    response = client.get("/patients/1")
    if response.status_code == 200:
        data = response.json()
        assert "id" in data
        assert data["id"] == 1
    else:
        assert response.status_code == 404

def test_risk_assessment_structure_and_cache():
    """
    Test the Machine Learning endpoint for correct data structure,
    and verify that the LRU Cache performs faster on subsequent calls.
    """
    start_time_cold = time.time()
    response_cold = client.get("/patients/1/risk-assessment")
    time_cold = time.time() - start_time_cold

    if response_cold.status_code == 200:
        data_cold = response_cold.json()
        
        # Verify the required keys exist in the ML output
        assert "risk_level" in data_cold
        assert "contributing_factors" in data_cold
        assert "system_recommendations" in data_cold 
        
        # Warm Start Test
        start_time_warm = time.time()
        response_warm = client.get("/patients/1/risk-assessment")
        time_warm = time.time() - start_time_warm
        
        assert response_warm.status_code == 200
        data_warm = response_warm.json()
        
        # Remove the changing timestamp from both before comparing
        data_cold.pop("assessment_timestamp", None)
        data_warm.pop("assessment_timestamp", None)
        
        assert data_cold == data_warm
        assert time_warm < time_cold

def test_invalid_patient_risk():
    """Test that the system properly handles risk assessments for non-existent patients."""
    response = client.get("/patients/99999/risk-assessment")
    assert response.status_code == 404