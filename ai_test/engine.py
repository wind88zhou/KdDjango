"""AI evaluation engine: calls an OpenAI-compatible endpoint or falls back to
a deterministic local scoring mode so the module is usable without external keys.
"""
import difflib
import json

import requests


def similarity(expected, actual):
    """Return a 0..1 similarity score using sequence matching."""
    return round(difflib.SequenceMatcher(None, (expected or '').strip(), (actual or '').strip()).ratio(), 4)


def call_model(endpoint, model, prompt, api_key=''):
    """Call an OpenAI-compatible chat completions endpoint."""
    headers = {'Content-Type': 'application/json'}
    if api_key:
        headers['Authorization'] = 'Bearer ' + api_key
    payload = {
        'model': model or 'gpt-3.5-turbo',
        'messages': [{'role': 'user', 'content': prompt}],
        'temperature': 0,
    }
    response = requests.post(endpoint.rstrip('/') + '/chat/completions',
                             json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()
    return data['choices'][0]['message']['content']
