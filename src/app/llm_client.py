# %%
import os
import json
from openai import OpenAI
from dotenv import load_dotenv

api_key = os.getenv('OPENAI_API_KEY')

openai = OpenAI()


if not api_key:
    print("No API Key was found")

REQUIRED_KEYS = {
    "category",
    "priority",
    "suggested_assignee",
    "confidence",
    "explanation",
}



system_prompt = """
You are a helpful customer support triage assistant And ANSWER ONLY IN JSON FORMAT """

user_prompt = """
Return ONLY JSON with these keys:
category, priority, suggested_assignee, confidence, explanation

Ticket:
I cannot login and my subscription is valid
"""

def clean_llm_json(text: str) -> str:
    """
    Remove markdown fences and whitespace from LLM output.
    """
    text = text.strip()

    if text.startswith("```"):
        text = text.replace("```json", "")
        text = text.replace("```", "")
        text = text.strip()

    return text


def call_llm(prompt: str) -> dict:
    response = openai.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        temperature=0.2,  # low temperature for structured output
        max_tokens=400,
        
    )


    raw_text = clean_llm_json(response.choices[0].message.content)
    print("RAW CLEANED:", raw_text)

    try:
        parsed = json.loads(raw_text)

    except json.JSONDecodeError as e:
        print("\n❌ LLM returned invalid JSON")
        print("----- RAW RESPONSE START -----")
        print(raw_text)
        print("----- RAW RESPONSE END -----\n")
        raise RuntimeError("Failed to parse LLM response as JSON") from e

    # ---- 4. Validate required keys ----
    missing = REQUIRED_KEYS - parsed.keys()
    if missing:
        print("\n❌ LLM JSON missing required keys:", missing)
        print("----- PARSED JSON -----")
        print(json.dumps(parsed, indent=2))
        raise RuntimeError(f"LLM response missing keys: {missing}")

    return parsed





prompt = """
Return ONLY valid JSON with EXACTLY these keys:
- category
- priority
- suggested_assignee
- confidence
- explanation

Ticket:
I cannot login and my subscription is valid.
"""

jsdon = call_llm(prompt)
print(jsdon)