#!/usr/bin/env python3
"""Detailed test to show non-deterministic variations"""
import requests
import json
import re

def extract_key_parts(response_text):
    """Extract the variable parts from the response"""
    # Extract the greeting/opening line
    understanding_match = re.search(r'\*\*Understanding your issue:\*\*\n(.+?)\.', response_text)

    # Extract timeframe mentions
    timeframes = re.findall(r'\d+-\d+ business days', response_text)

    # Extract the first reason
    reason_match = re.search(r'1\. (.+?) -', response_text)

    return {
        'opening': understanding_match.group(1) if understanding_match else "N/A",
        'timeframes': timeframes,
        'first_reason': reason_match.group(1) if reason_match else "N/A"
    }

def test_response_variability():
    """Send same question 3 times and compare variations"""
    url = "http://localhost:8000/chat"
    message = {"message": "I need a refund for my purchase"}

    print("=" * 80)
    print("🎲 NON-DETERMINISTIC AGENT TEST")
    print("=" * 80)
    print(f"Sending: '{message['message']}'")
    print("Same input repeated 3 times → Expect DIFFERENT outputs\n")

    responses = []

    for i in range(1, 4):
        try:
            response = requests.post(url, json=message, timeout=10)
            data = response.json()

            if 'response' in data:
                responses.append(data['response'])
                print(f"✓ Response {i} received")
            else:
                print(f"✗ Response {i} error: {data}")

        except Exception as e:
            print(f"✗ Error on attempt {i}: {e}")

    # Analyze differences
    print("\n" + "=" * 80)
    print("📊 COMPARING RESPONSES")
    print("=" * 80)

    for i, resp in enumerate(responses, 1):
        parts = extract_key_parts(resp)
        print(f"\nResponse {i}:")
        print(f"  Opening: '{parts['opening']}'")
        print(f"  Timeframes mentioned: {parts['timeframes']}")
        print(f"  First reason: '{parts['first_reason']}'")

    # Check if responses are actually different
    print("\n" + "=" * 80)
    if len(set(responses)) > 1:
        print("✅ SUCCESS: Responses are DIFFERENT (Non-deterministic)")
        print(f"   {len(set(responses))} unique responses out of {len(responses)} attempts")
    else:
        print("⚠️  WARNING: All responses were identical (Deterministic)")
        print("   This might indicate caching or insufficient randomization")

    print("=" * 80)

    # Show a snippet of actual differences
    print("\n📝 SAMPLE VARIATIONS:\n")
    for i, resp in enumerate(responses[:2], 1):
        print(f"Response {i} (first 250 chars):")
        print(resp[:250])
        print()

if __name__ == "__main__":
    test_response_variability()
