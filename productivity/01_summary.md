# Summary of the AI-38 assignment brief

AI-38 asks for a Streamlit app, built in about three hours, that helps procurement teams judge their suppliers. The user uploads a purchase-order CSV (at least 150 rows, eight set columns). The app checks the file, uses pandas to compute each supplier's on-time rate, rejection rate and average price, and combines them into a weighted score defined in code. The Groq API then writes a review note for each supplier, an improvement email for the lowest scorer, and a one-paragraph summary of the whole supplier base. The critical rule is that ranking comes only from the coded score, never from AI judgement, and the formula and weights must be visible. Submission needs a GitHub repository, a live Streamlit link, a README, ten logged tests and one honestly reported prompt change.

*Source: the AI-38 assignment PDF. About 125 words.*
