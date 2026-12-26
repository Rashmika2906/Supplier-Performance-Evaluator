# Reflection

For AI-38 I built a Supplier Performance Evaluator in Streamlit. It uses pandas to score each supplier on on-time delivery, quality and cost. Groq's AI then writes a review note, an improvement email and a summary. The code does the ranking, and the AI only writes about the numbers. I deployed it on Streamlit Cloud and wrote 66 tests.

The hardest moment was when the AI step kept failing. First the model I started with was retired by Groq and gave a 404. Then the replacement returned empty answers, because its hidden thinking used up the token limit. I also pasted my API key into the wrong file and had to delete it and make a new one. I learned to read the error message first instead of guessing.

Changing one line in a prompt made a real difference, but not always in the way I expected. For the review note I changed "Keep each point concrete" to "Every strength and issue must cite at least one figure from the data," and the score went down from 94% to 89%, because the AI started adding numbers that were not in the data. The other rewrites helped a lot: the summary went from 33% to 100% and the slide outline from 17% to 100%. This taught me that a prompt change must be re-tested, because a change that sounds sensible can make things worse.

I learned not to trust AI-written code until it is tested. The tests caught a bug that was added while fixing another one, and a supplier with a single order was ranking first until I added a minimum-orders rule. I also checked two scores by hand to make sure the app matched.

Next time I would test the live app earlier, keep secrets out of every committed file from the start, and try the tool on real, anonymised purchase data.