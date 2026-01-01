#!/usr/bin/env python3
"""Test script to demonstrate non-deterministic behavior"""
import requests
import json

def test_response_variability():
    """Send same question 3 times and show different responses"""
    url = "http://localhost:8000/chat"
    message = {"message": "I need a refund"}

    print("=" * 70)
    print("NON-DETERMINISTIC AGENT TEST")
    print("Sending the SAME question 3 times...")
    print("=" * 70)

    for i in range(1, 4):
        print(f"\n{'='*70}")
        print(f"ATTEMPT {i}: '{message['message']}'")
        print('='*70)

        try:
            response = requests.post(url, json=message)
            data = response.json()

            if 'response' in data:
                # Print first 300 characters to see differences
                print(data['response'][:350])
                print("\n[...truncated...]")
            else:
                print(f"Error: {data}")

        except Exception as e:
            print(f"Error: {e}")

    print("\n" + "=" * 70)
    print("NOTICE THE DIFFERENCES:")
    print("- Different greetings")
    print("- Different time frames")
    print("- Different phrasings")
    print("- Varied suggestions")
    print("=" * 70)
    print("\nThis demonstrates NON-DETERMINISTIC behavior!")
    print("Same input → Different outputs\n")

if __name__ == "__main__":
    test_response_variability()
