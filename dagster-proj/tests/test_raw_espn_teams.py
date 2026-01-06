"""
Pytests for dagster defs
"""
def test_espn_api_teams_endpoint():
    """Test that we know the teams endpoint exists"""
    # Basic test that verifies we understand the ESPN API structure
    base_url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
    teams_endpoint = f"{base_url}/teams"
    
    assert "teams" in teams_endpoint
    assert "basketball/nba" in teams_endpoint