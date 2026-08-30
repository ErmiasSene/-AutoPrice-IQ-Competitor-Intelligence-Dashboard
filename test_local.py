"""Local test script for AutoPrice-IQ."""
import requests
import json
import time

BASE = "http://127.0.0.1:8000"

def test(name, method, url, data=None):
    print(f"\n{'='*60}")
    print(f"TEST: {name}")
    print(f"{'='*60}")
    
    try:
        if method == "GET":
            r = requests.get(f"{BASE}{url}", timeout=60)
        else:
            r = requests.post(f"{BASE}{url}", json=data, timeout=60)
        
        print(f"Status: {r.status_code}")
        result = r.json()
        print(json.dumps(result, indent=2, default=str))
        
        if r.status_code == 200:
            print(f"PASSED")
        else:
            print(f"FAILED (status {r.status_code})")
        
        return result
    except requests.exceptions.ConnectionError:
        print("FAILED — server not running. Start with: uvicorn app.main:app --reload")
        return None
    except Exception as e:
        print(f"FAILED — {e}")
        return None


def main():
    print("\n AutoPrice-IQ Local Test Suite")
    print("=" * 60)
    
    # Test 1: Health
    test("Health Check", "GET", "/health")
    
    # Test 2: List Products
    test("List Products", "GET", "/products")
    
    # Test 3: Get Single Product
    test("Get Product Details", "GET", "/products/prod-001")
    
    # Test 4: Invalid Product
    test("Invalid Product (expect 404)", "GET", "/products/invalid-id")
    
    # Test 5: AI Pricing — Headphones
    print("\n" + "=" * 60)
    print("TEST: AI Pricing Analysis — Headphones (calls Groq)")
    print("=" * 60)
    t0 = time.time()
    result = test("Pricing: Headphones", "POST", "/pricing/analyze",
                  {"product_id": "prod-001"})
    
    if result and result.get("recommendation"):
        rec = result["recommendation"]
        print(f"\n--- PRICING RESULT ---")
        print(f"Current Price:     ${result['product']['current_price']:.2f}")
        print(f"Recommended Price: ${rec['recommended_price']:.2f}")
        print(f"Action:            {rec['action'].upper()}")
        print(f"Confidence:        {rec['confidence_score']:.0%}")
        print(f"Urgency:           {rec['urgency']}")
        print(f"Reasoning:         {rec['reasoning']}")
        print(f"Processing Time:   {result['processing_time_seconds']:.2f}s")
    
    # Test 6: AI Pricing — Fitness Watch
    test("Pricing: Fitness Watch", "POST", "/pricing/analyze",
         {"product_id": "prod-002"})
    
    # Test 7: AI Pricing — Coffee
    test("Pricing: Coffee Beans", "POST", "/pricing/analyze",
         {"product_id": "prod-003"})
    
    # Test 8: Analyze All
    test("Analyze ALL Products", "POST", "/pricing/analyze-all")
    
    print("\n" + "=" * 60)
    print("ALL TESTS COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()