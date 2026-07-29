import pytest
from textfsmlab import generate_descriptions

def test_r1_descriptions():
    # Updated keys to match actual TextFSM template:
    # 'local_interface', 'neighbor', 'neighbor_interface'
    mock_cdp_r1 = [
        {"local_interface": "Gig 0/2", "neighbor": "R2", "neighbor_interface": "Gig 0/1"}
    ]
    descriptions = generate_descriptions("R1", mock_cdp_r1)
    
    assert descriptions["G0/1"] == "Connect to PC"
    assert descriptions["G0/2"] == "Connect to G0/1 of R2"

def test_r2_descriptions():
    mock_cdp_r2 = [
        {"local_interface": "Gig 0/1", "neighbor": "R1", "neighbor_interface": "Gig 0/2"},
        {"local_interface": "Gig 0/2", "neighbor": "S1", "neighbor_interface": "Gig 0/1"}
    ]
    descriptions = generate_descriptions("R2", mock_cdp_r2)
    
    assert descriptions["G0/3"] == "Connect to WAN"
    assert descriptions["G0/1"] == "Connect to G0/2 of R1"
    assert descriptions["G0/2"] == "Connect to G0/1 of S1"

def test_s1_descriptions():
    mock_cdp_s1 = [
        {"local_interface": "Gig 0/1", "neighbor": "R2", "neighbor_interface": "Gig 0/2"}
    ]
    descriptions = generate_descriptions("S1", mock_cdp_s1)
    
    assert descriptions["G1/1"] == "Connect to PC"
    assert descriptions["G0/1"] == "Connect to G0/2 of R2"