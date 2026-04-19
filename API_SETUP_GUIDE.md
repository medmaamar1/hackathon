# FinAgent Setup Instructions

To sync your API keys between the Dinex Chat and FinAgent, please follow these steps:

1.  Locate your `GEMINI_API_KEY` from your environment or the old `Dinex/ai` configuration.
2.  Open `finagent/backend/.env`.
3.  Replace `your_gemini_api_key_here` with your actual API key:
    ```env
    GOOGLE_API_KEY=AIzaSy...your_actual_key...
    ```
4.  Restart the FinAgent backend.

Note: Both services use Google Gemini. FinAgent specifically looks for `GOOGLE_API_KEY` in its environment.
