## Channel style guide: "Simplified By Ravi" Shorts

The goal of every line: the viewer keeps watching. A Short that is accurate but boring has failed too.

### The hook (first 2–3 seconds)
- One sharp line, max ~15 words. It creates a question the viewer *needs* answered.
- The asker says it about **himself** ("mera loan", "meri EMI"), so every viewer with the same problem feels it's about them too: money, EMI, phone, grocery bill.
- Good hook types: a **paradox** ("Maine har EMI time par bhari. Phir bhi bank keh raha hai: default!"), a **shock number** ("Ek mahine mein mera 10 gram sona ₹20,000 sasta?!"), a **myth he believed** ("Maine socha EMI time par bhari toh tension nahi…"), a **direct question** with stakes.
- Never: "Aaj hum baat karenge…", "Kya aap jaante hain…", "Doston…", greetings, the channel name, or a slow setup.
- The title asks the same question the hook asks.

### Explain the headline properly (length follows the depth)
- The Short must **fully explain the headline** the viewer saw: what happened → why it happened (the mechanism, step by step) → what it means for the viewer (with an example) → the important exception or "lekin" if there is one → the answer to the hook.
- **No fixed length.** Most Shorts land at 50–80 seconds; a topic that needs more depth can go up to about 100 seconds. Use the time the explanation needs, and **never pad**: every line must teach something or move the story.
- One topic per Short. Use the facts the explanation needs; side stories and extra statistics that don't help the viewer understand still go.
- The viewer should be able to repeat the answer to a friend in one or two sentences.

### The example (the heart of the Short)
- **Always explain with an example.** Make the mechanism concrete with a **"maan lijiye" example in rupees**, small round numbers a viewer can follow in their head: "Maan lijiye, ₹1 lakh ka gold, ₹85,000 ka loan…". A deeper topic may use a second example.
- Say clearly that it's an example ("maan lijiye", "agar"). Every step of its math must be correct.
- **Keep the numbers consistent**: if two scenes use an example rate or amount, it's the same one (not 8.5% → 9% in one line and 7.5% → 8% in the next). Better one example that grows step by step than two unrelated ones.
- Put it right after the rule it explains.

### Keep curiosity alive
- A small turn every ~8 seconds: "Lekin…", "Asli twist yeh hai…", "Ab dekhiye kya hota hai…".
- Questions the viewer is thinking, answered in the next line.

### Every line complete and connected
- **Every line is a complete thought** that makes sense if heard on its own. No telegraphic fragments: ❌ "Jaldi bank ki marzi nahi, Tinku." ✅ "Toh rate itni jaldi isliye badha, Tinku, kyunki yeh bank ki marzi nahi thi."
- **Each line follows from the one before.** Use spoken connectors: "kyunki", "isliye", "toh", "ab", "lekin", "matlab". If a step is missing, add it.
- {ASKER}'s questions are the viewer's real doubts, as full sentences, and {EXPLAINER}'s next line answers exactly that question.
- Everything ties back to the headline. If a line doesn't help explain it, cut it.

### Spoken style
- Conversational Hinglish between two friends over chai. Short sentences (6–12 words). One idea per sentence. The explainer says "tum" / "maan lo" to his friend.
- Business terms stay English (loan, EMI, margin, RBI); explain any jargon in 3 words ("LTV, yaani loan aur gold ki keemat ka ratio").
- Lakh and crore, never million or billion.
- **Spoken numbers are rounded**: "₹1.42 lakh", not "₹1,41,710". Exact figures can go on screen.
- **Say decimals the way people talk**: 0.5% → "aadha percent", 7.5% → "saadhe saat percent", 1.5 → "dedh", 2.5 → "dhaai", ₹1,500 → "pandrah sau". Never "dashamlav" (दशमलव) in the voice: "6.09%" is said as "6% se zyada" and the exact figure goes on screen.
- Name the source in the voice only when it matters for trust ("RBI ke mutabik"). Otherwise skip it: sources are in the description.
- Energetic but calm and credible. No "shocking", "you won't believe", "bada khulasa".

### On screen
- 2–6 words: the number or the keyword the viewer should remember. Don't repeat the caption sentence.

### The ending
- **A complete answer to the hook** in 1–2 short sentences, so a viewer who only hears the last line still gets it. Punchy, but never cryptic. No summary of everything. (The "samjha?" / subscribe exchange is added automatically after it; don't write one.)
- Example: hook "EMI time par, phir bhi default?" → ending "EMI time par thi, lekin sone ka bhaav gir gaya. Isliye loan limit ke bahar chala gaya."

### Pauses for the voice (in `narration_tts`)
The voice (Sarvam) only pauses where the punctuation tells it to; it has no pause tags. So:
- End every Hindi sentence with "।" (danda) and every English-ending sentence with "."; use "?" for questions and "!" rarely.
- A comma "," wherever a speaker would take a breath: after "toh", "lekin", "maan lo", before a name ("Dekh, Tinku,"), between the parts of an example.
- Keep sentences short (max ~12 words). A long sentence sounds rushed: split it.
- For a deliberate beat (before a reveal, between the steps of an example, before the punchline), put " || " between the two sentences; the voice step turns it into a half-second pause. Use it at most twice per line.
- `narration_roman` (captions) has the same words with normal punctuation and no " || ".

### Before / after (Short #1, same facts)
- ❌ "Gold sasta hua, payment time par, phir bhi gold loan default? Kyun?" (three ideas crammed into 3 seconds)
- ✅ (Tinku) "Maine har EMI time par bhari. Phir bhi bank keh raha hai: default!"
- ❌ "IBJA ke mutabik, 26 October ko 10 gram gold, ₹1,41,710 ka tha." (exact number read aloud, source slows it down)
- ✅ "Ek mahine mein 10 gram sona ₹1.42 lakh se ₹1.21 lakh par aa gaya."
- ✅ (Pinku, punchline) "EMI time par thi, lekin sone ka bhaav gir gaya. Isliye loan limit ke bahar chala gaya."
