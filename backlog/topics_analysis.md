# Long-video topic analysis (06 Dec 2026)

Gemini proposed 45 topics (with web search for what's current in India). Each was checked against YouTube search (Hindi results, long-form videos only) and scored out of 100:

| Part | Weight | What it measures |
|---|---|---|
| **Fit** | 40% | Gemini's 1–5 scores for curiosity, evergreen value, how explainable and visual it is, and whether public data exists |
| **Demand** | 30% | Median views of the top 10 existing Hindi videos (1 = under 30k … 5 = over 10 lakh) |
| **Gap** | 15% | How old the most-watched video is, plus a bonus if fewer than 3 videos passed 1 lakh views |
| **Outlier** | 15% | Best views-to-subscribers ratio: the topic pulled views beyond the channel's size |

Limits: YouTube search is only a proxy for demand, and Gemini's scores are judgment calls. Treat the order as a starting point.

**Your task:** pick the first **8** long-video topics (reply with their ids, e.g. T03, T11 ...). Mix pillars, and put 1–2 timely ones first.

| # | Id | Topic | Pillar | Score | Fit | Demand | Gap | Outlier | Median views | Top video |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | T02 | Airlines Doobti Hain, Par IndiGo Itna Profit Kaise Kamata Hai? | 🇮🇳 India Inc. | **94.0** | 5 | 5 | 4 | 4 | 11.2 lakh | [1.2 cr, 32 mo](https://youtu.be/Nh6MEokyaSM) |
| 2 | T16 | Stock Market Upar Jaye Ya Neeche, NSE Har Trade Se Kaise Kamata? | 💳 Paise ka system | **91.0** | 5 | 4 | 4 | 5 | 9.7 lakh | [61.1 lakh, 31 mo](https://youtu.be/GswqxJzK_lM) |
| 3 | T27 | Nayi Car Par 6 Mahine Ki Waiting List Asli Hai Ya Strategy? | 🏏 Big events | **91.0** | 5 | 4 | 5 | 4 | 4.7 lakh | [6.3 lakh, 38 mo](https://youtu.be/wu8oFS1BgDo) |
| 4 | T26 | Movie Release Se Pehle Hi Producers Profit Mein Kaise Aa Jaate? | 🏏 Big events | **89.4** | 4.8 | 5 | 5 | 2 | 11.2 lakh | [85.2 lakh, 40 mo](https://youtu.be/vKcHKPB-Tlo) |
| 5 | T30 | Samundar Ke Neeche Cables Se India Ka Internet Kaise Chalta Hai? | 🌍 Global tech | **86.4** | 4.8 | 3 | 5 | 5 | 2.4 lakh | [2.3 cr, 110 mo](https://youtu.be/6epiGBMXBDs) |
| 6 | T32 | Made-in-India iPhone Sasta Kyun Nahi Hota? Supply Chain Truth | 🌍 Global tech | **85.0** | 5 | 4 | 5 | 2 | 6.3 lakh | [11.3 lakh, 77 mo](https://youtu.be/ABPEHDqU9RM) |
| 7 | T18 | Gold Rate Sab Jagah Same Hai, Par Jewellery Bills Alag Kyun? | 💳 Paise ka system | **82.0** | 5 | 2 | 5 | 5 | 54,723 | [36.7 lakh, 44 mo](https://youtu.be/sjyEeEBt0Mw) |
| 8 | T04 | Amul Farmers Ko 80% Paisa Dekar Bhi Itna Sasta Kaise Hai? | 🇮🇳 India Inc. | **81.8** | 4.6 | 3 | 5 | 4 | 2.2 lakh | [1.0 cr, 50 mo](https://youtu.be/1CR3hS5Y-PI) |
| 9 | T17 | Airport Lounge Sirf ₹2 Mein Kaise Milta Hai? Asli Economics | 💳 Paise ka system | **80.4** | 4.8 | 2 | 5 | 5 | 40,132 | [10.0 lakh, 61 mo](https://youtu.be/iN9RTr3cm4M) |
| 10 | T45 | Flight Ticket Har Ghante Mehngi Kyun Hoti Hai? Seat Pricing | 🧠 Dimaag ka khel | **79.0** | 5 | 2 | 4 | 5 | 73,589 | [1.3 lakh, 17 mo](https://youtu.be/iiVKUk3s_RQ) |
| 11 | T15 | Mutual Fund Companies Market Girne Par Bhi Kaise Kamati Hain? | 💳 Paise ka system | **78.8** | 4.6 | 2 | 5 | 5 | 43,472 | [59.8 lakh, 59 mo](https://youtu.be/leIiFgI79Ek) |
| 12 | T35 | Free Gmail Aur Photos Dekar Google Cloud Se Kaise Kamata Hai? | 🌍 Global tech | **77.4** | 4.8 | 2 | 4 | 5 | 89,684 | [2.6 lakh, 13 mo](https://youtu.be/tA_G_YyMQ1M) |
| 13 | T09 | Naye Rivals Aakar Bhi Asian Paints Ko Kyun Nahi Hara Paate? | 🇮🇳 India Inc. | **74.4** | 4.8 | 2 | 5 | 3 | 64,492 | [6.9 lakh, 60 mo](https://youtu.be/jGT6ob8hV6M) |
| 14 | T06 | Reliance Aur Adani Data Centers Par Billions Kyun Laga Rahe? | 🇮🇳 India Inc. | **74.2** | 4.4 | 3 | 3 | 4 | 1.4 lakh | [5.9 lakh, 13 mo](https://youtu.be/Ho7yc-gDcd0) |
| 15 | T11 | Gold Loan Companies Bina Credit Score Ke Loan Kaise Deti Hain? | 💳 Paise ka system | **73.0** | 5 | 1 | 5 | 4 | 10,221 | [6.2 lakh, 27 mo](https://youtu.be/9gavz0u7Vjw) |
| 16 | T20 | BCCI Duniya Ka Sabse Ameer Cricket Board Kaise Bana? | 🏏 Big events | **71.4** | 4.8 | 2 | 5 | 2 | 75,691 | [48.0 lakh, 48 mo](https://youtu.be/s4Tt0tWnVco) |
| 17 | T24 | Saal Mein Sirf 45 Din Mein Wedding Hotels Poore Saal Ka Kamate? | 🏏 Big events | **71.4** | 4.8 | 2 | 2 | 5 | 55,013 | [3.1 lakh, 1 mo](https://youtu.be/nmYVeru8mUw) |
| 18 | T25 | IPL Ke Baad Kabaddi Aur Football Leagues Paisa Kaise Kamati? | 🏏 Big events | **69.8** | 4.6 | 2 | 2 | 5 | 58,575 | [2.5 lakh, 1 mo](https://youtu.be/Kpq7R7epdd4) |
| 19 | T29 | Google Aur Meta Apne Khud Ke AI Chips Kyun Bana Rahe Hain? | 🌍 Global tech | **69.8** | 4.6 | 1 | 4 | 5 | 29,179 | [23.1 lakh, 12 mo](https://youtu.be/RBmOgQi4Fr0) |
| 20 | T39 | Cafe Mein Medium Coffee Bechna Sirf Ek Trick Hai? Decoy Effect | 🧠 Dimaag ka khel | **68.4** | 4.8 | 2 | 3 | 3 | 94,212 | [94,212, 11 mo](https://youtu.be/jhTDlUxWlgs) |
| 21 | T12 | Credit Card Par 5% Cashback Ka Paisa Aakhir Kaun Deta Hai? | 💳 Paise ka system | **67.0** | 5 | 1 | 4 | 3 | 17,526 | [38,261, 20 mo](https://youtu.be/qsq9m4C72dY) |
| 22 | T13 | No-Cost EMI Sach Mein Free Hoti Hai Ya Koi Aur Bharta Hai? | 💳 Paise ka system | **67.0** | 5 | 2 | 1 | 4 | 98,205 | [10.4 lakh, 2 mo](https://youtu.be/OCXmJvD1RUg) |
| 23 | T19 | Coldplay Se Diljit Tak: India Mein Concerts Ka Business Model | 🏏 Big events | **66.8** | 4.6 | 1 | 4 | 4 | 5,411 | [3.5 lakh, 18 mo](https://youtu.be/8Ssx232ZXa4) |
| 24 | T01 | Blinkit 10-Minute Delivery Mein Paisa Kaise Kamata Hai? | 🇮🇳 India Inc. | **65.4** | 4.8 | 1 | 4 | 3 | 18,343 | [3.1 lakh, 13 mo](https://youtu.be/XUx95UAH1_Q) |
| 25 | T14 | Insurance Companies Claim Dene Ke Baad Bhi Profit Kaise Kamati? | 💳 Paise ka system | **65.4** | 4.8 | 1 | 5 | 2 | 20,092 | [26.2 lakh, 50 mo](https://youtu.be/qtr6SE2jWlQ) |
| 26 | T03 | PVR Ticket Se Zyada Popcorn Se Kaise Kamata Hai? | 🇮🇳 India Inc. | **64.0** | 5 | 1 | 5 | 1 | 10 | [27,349, 40 mo](https://youtu.be/DkWhW0qmaN4) |
| 27 | T36 | ₹12,000 Ke Budget Phones Par Companies Profit Kaise Kamati Hain? | 🌍 Global tech | **64.0** | 5 | 1 | 5 | 1 | 18 | [33, 52 mo](https://youtu.be/YPyIA3SD_ts) |
| 28 | T07 | Private Hospitals Ka Bill Itna Zyada Kyun Aata Hai? | 🇮🇳 India Inc. | **63.8** | 4.6 | 1 | 5 | 2 | 1,765 | [56,022, 49 mo](https://youtu.be/Wf-10OJ1ykM) |
| 29 | T34 | EV Battery Sasti Hone Par Bhi Electric Cars Mehngi Kyun Hain? | 🌍 Global tech | **63.8** | 4.6 | 1 | 2 | 5 | 2,564 | [20,062, 0 mo](https://youtu.be/_-qd1bxnqf8) |
| 30 | T44 | Saste Annual Gym Memberships Ka Asli Business Model Kya Hai? | 🧠 Dimaag ka khel | **62.4** | 4.8 | 1 | 1 | 5 | 19,349 | [6.0 lakh, 2 mo](https://youtu.be/hnq7t3doOv8) |

## Details

### 1. T02: Airlines Doobti Hain, Par IndiGo Itna Profit Kaise Kamata Hai?
- **Question:** Why does IndiGo stay profitable while most Indian airlines struggle or go bankrupt?
- **Angle:** IndiGo keeps seat costs ultra-low through massive bulk Airbus orders, sale-and-leaseback gains, and rapid aircraft turnaround times while rivals struggle with fleet complexity.
- **Why now:** IndiGo and Air India together control over 90% of domestic traffic in 2026 amid policy debate over airport operators investing in airlines.
- **Likely sources:** InterGlobe Aviation (IndiGo) FY26 annual report; DGCA monthly domestic air traffic reports; CAPA India aviation outlook
- **Biggest existing video:** "How Airlines Make Money? | How to get Cheapest Tickets? | Case Study | Dhruv Rathee" by Dhruv Rathee (1.2 cr views, 32 months old)
- **YouTube search used:** `indigo airline profit business model` · strong videos (1 lakh+): 9
- ⚠️ Keep the Adani airport cross-ownership debate strictly factual around OMDA rules without taking sides.

### 2. T16: Stock Market Upar Jaye Ya Neeche, NSE Har Trade Se Kaise Kamata?
- **Question:** How do stock exchanges like NSE and BSE earn money on every single trade whether investors win or lose?
- **Angle:** Stock exchanges operate like toll booths on every buy and sell order, earning from transaction charges, market data feeds, clearing float, and listing fees regardless of market direction.
- **Why now:** SEBI's tighter F&O contract size and intraday surveillance rules reshaped retail derivative volumes in 2026 alongside ongoing NSE IPO anticipation.
- **Likely sources:** NSE / BSE FY26 annual reports and investor presentations; SEBI annual report and F&O regulatory circulars; CDSL / NSDL annual reports
- **Biggest existing video:** "Google Se Paisa Kaise Kamaye 2025 || Paise Kaise Kamaye || Paise Kaise Kamaye Google Se" by A2Z PROCESS (61.1 lakh views, 31 months old)
- **YouTube search used:** `nse bse paisa kaise kamata hai` · strong videos (1 lakh+): 10
- ⚠️ Avoid any stock-price commentary on BSE or NSE IPO valuation; focus strictly on exchange revenue mechanics.

### 3. T27: Nayi Car Par 6 Mahine Ki Waiting List Asli Hai Ya Strategy?
- **Question:** Why do popular Indian SUVs have 6-month waiting lists even when car factories produce millions of units?
- **Angle:** Long car waiting lists aren't always pure factory shortages—automakers balance limited variant production, dealer inventory allocation, and high-margin top-trim prioritization to protect pricing power and avoid discounts.
- **Likely sources:** SIAM (Society of Indian Automobile Manufacturers) wholesale & dispatch data; FADA (Federation of Automobile Dealers Associations) inventory reports; Maruti Suzuki / Mahindra & Mahindra FY26 annual reports
- **Biggest existing video:** "How To Get Best Offer On New Car — Step-By-Step Guide To Negotiate Like #ProfM" by V3Cars (6.3 lakh views, 38 months old)
- **YouTube search used:** `car waiting period business strategy india` · strong videos (1 lakh+): 2
- ⚠️ Explain manufacturing capacity planning and trim mix fairly without claiming intentional customer deception.

### 4. T26: Movie Release Se Pehle Hi Producers Profit Mein Kaise Aa Jaate?
- **Question:** How do producers of big-budget Indian movies recover most of their costs before release day?
- **Angle:** Big-budget Indian filmmakers de-risk theatrical flops by selling satellite, digital OTT, and music rights upfront—often recovering 60–75% of the budget before a single cinema ticket is sold.
- **Likely sources:** FICCI-EY Media & Entertainment Report (film segment breakdown); Ormax Media theatrical & OTT rights reports; Saregama / Tips Music / T-Series licensing disclosures
- **Biggest existing video:** "How Bollywood Movies Earn Money?" by Nitish Rajput (85.2 lakh views, 40 months old)
- **YouTube search used:** `movie ott rights producers profit model` · strong videos (1 lakh+): 2
- ⚠️ Focus on deal structures (non-theatrical vs theatrical) rather than gossip around specific stars or box-office disputes.

### 5. T30: Samundar Ke Neeche Cables Se India Ka Internet Kaise Chalta Hai?
- **Question:** How do undersea fiber-optic cables carry 99% of India's global internet data, and who pays to lay them?
- **Angle:** Nearly all international internet and AI traffic travels through privately funded undersea fiber-optic cables rather than satellites, making coastal landing stations in Mumbai, Chennai, and now Vizag geopolitical and economic choke points.
- **Why now:** In 2026, Google announced a new Visakhapatnam subsea gateway under its $15 billion India plan linking India directly to Singapore, South Africa, and Australia.
- **Likely sources:** Google "America-India Connect" Visakhapatnam subsea announcement (2026); TRAI Consultation Papers on Submarine Cable Landing Stations; TeleGeography Submarine Cable Map & Tata Communications annual report
- **Biggest existing video:** "How INTERNET Works via Cables in Hindi | Who Owns The Internet ? | Submarine Cables Map in INDIA" by SidTalk (2.3 cr views, 110 months old)
- **YouTube search used:** `undersea internet cables india kaise kaam karta hai` · strong videos (1 lakh+): 6
- ⚠️ Great visual potential with cable route maps and repair-ship logistics.

### 6. T32: Made-in-India iPhone Sasta Kyun Nahi Hota? Supply Chain Truth
- **Question:** If iPhones are assembled in India now, why don't they cost much less—and how much of an iPhone is actually made here?
- **Angle:** Local final assembly saves import tariffs and builds jobs, but high-value chips, displays, and camera modules are still imported—and Apple makes most of its profit from high-margin global hardware pricing and App Store/iCloud services.
- **Likely sources:** Apple Inc. FY26 10-K filing (Products vs Services gross margin); ICEA (India Cellular & Electronics Association) smartphone export & PLI data; Ministry of Electronics & IT (MeitY) PLI scheme reports
- **Biggest existing video:** "iPhone इतना महंगा क्यों है ? | why iphone is so costly (in Hindi)" by Factube World (11.3 lakh views, 77 months old)
- **YouTube search used:** `made in india iphone sasta kyun nahi hai` · strong videos (1 lakh+): 2
- ⚠️ Verify India domestic value-addition percentages from MeitY / ICEA reports rather than guessing.

### 7. T18: Gold Rate Sab Jagah Same Hai, Par Jewellery Bills Alag Kyun?
- **Question:** If gold costs the same everywhere, why do final jewellery bills vary wildly across stores?
- **Angle:** Since 24K gold rates are standardized, jewellers earn thin margins on plain gold coins and make their real profits from making charges, wastage formulas, and high-margin diamond-studded designs.
- **Likely sources:** Titan Company (Tanishq) / Kalyan Jewellers FY26 annual reports; World Gold Council India gold demand reports; BIS hallmarking and HUID consumer guidelines
- **Biggest existing video:** "Kalyan Jewellers | Business Case Study  Finally Revealed | Rahul malodia" by CA Rahul Malodia (36.7 lakh views, 44 months old)
- **YouTube search used:** `jewellery making charges business model india` · strong videos (1 lakh+): 3
- ⚠️ Avoid alleging unfair practices by any specific jeweller; explain standard industry studded-ratio and making-charge economics.

### 8. T04: Amul Farmers Ko 80% Paisa Dekar Bhi Itna Sasta Kaise Hai?
- **Question:** How does Amul return most of its revenue to farmers while keeping milk and butter cheaper than corporate rivals?
- **Angle:** Amul acts as a farmer-owned cooperative federation that eliminates corporate equity payouts and middlemen, returning roughly 80% of the consumer rupee to dairy farmers while maintaining massive cold-chain scale.
- **Likely sources:** GCMMF (Amul) annual report and turnover disclosures; NDDB (National Dairy Development Board) dairy statistics; CRISIL / ICRA Indian dairy sector reports
- **Biggest existing video:** "How Amul Saved India | The Untold Story of White Revolution | Dhruv Rathee" by Dhruv Rathee (1.0 cr views, 50 months old)
- **YouTube search used:** `amul business model kaise kaam karta hai` · strong videos (1 lakh+): 6
- ⚠️ Verify exact farmer-payout percentage from the latest GCMMF annual report before scripting.

### 9. T17: Airport Lounge Sirf ₹2 Mein Kaise Milta Hai? Asli Economics
- **Question:** Who pays for the food and drinks when you enter an airport lounge for ₹2?
- **Angle:** Your ₹2 card swipe doesn't pay for the buffet—card issuers, Visa/Mastercard/RuPay, and airport concessionaires pay lounge operators around ₹800–₹1,200 per visit as a customer acquisition cost for high-spending travelers.
- **Likely sources:** DreamFolks Services annual report and investor presentations; Adani Airport Holdings / GMR Airports non-aero revenue disclosures; Visa / Mastercard / NPCI lounge program disclosures
- **Biggest existing video:** "Free Credit Card Debit Card Airport Lounge Access | How to use free Airport Lounge" by MallicK TecH (10.0 lakh views, 61 months old)
- **YouTube search used:** `airport lounge 2 rupees kaise milta hai` · strong videos (1 lakh+): 3
- ⚠️ Do not name or promote specific credit cards for lounge access; stick to the B2B billing chain.

### 10. T45: Flight Ticket Har Ghante Mehngi Kyun Hoti Hai? Seat Pricing
- **Question:** Why do two people sitting next to each other on the same flight pay wildly different ticket prices?
- **Angle:** Airlines slice every plane cabin into dozens of hidden fare buckets managed by real-time yield algorithms, while charging extra for seat selection, priority boarding, and bags so leisure flyers subsidize last-minute business travelers—and vice versa.
- **Likely sources:** IndiGo / SpiceJet ancillary revenue per passenger disclosures (annual reports); DGCA airfare monitoring and fare-bucket advisories; IATA airline revenue management & ancillary revenue reports
- **Biggest existing video:** "Meesho Price कैसे बढ़ाये ? How to change Meesho Price for my listing? How to Find Meesho Product id?" by ECommerce Algorithm (1.3 lakh views, 17 months old)
- **YouTube search used:** `flight ticket price kaise badhta hai algorithm` · strong videos (1 lakh+): 1
- ⚠️ Keep clear distinction between real inventory-bucket pricing and browser-cookie myths.

### 11. T15: Mutual Fund Companies Market Girne Par Bhi Kaise Kamati Hain?
- **Question:** How do mutual fund companies make steady profits even during a stock market downturn?
- **Angle:** Asset management companies charge a daily percentage fee (TER) on total assets under management regardless of whether your portfolio goes up or down, turning sticky monthly SIPs into predictable annuity revenue.
- **Why now:** SEBI's overhauled Mutual Fund Regulations, 2026 took effect in April 2026, introducing Life Cycle Funds, a 50% thematic overlap cap, and the MF Lite regime.
- **Likely sources:** SEBI (Mutual Funds) Regulations, 2026; AMFI monthly SIP and AUM industry data; HDFC AMC / Nippon Life India AMC FY26 annual reports
- **Biggest existing video:** "How Banks Earn Money? | Business Model of Banks | Dhruv Rathee" by Dhruv Rathee (59.8 lakh views, 59 months old)
- **YouTube search used:** `mutual fund company kaise kamati hai` · strong videos (1 lakh+): 2
- ⚠️ Do not recommend specific funds or give investment advice; explain only how AMC fee math and SEBI rules work.

### 12. T35: Free Gmail Aur Photos Dekar Google Cloud Se Kaise Kamata Hai?
- **Question:** How does giving away 15 GB of free Gmail and Google Photos turn into a massive subscription cash machine?
- **Angle:** Giving away 15 GB of free Gmail, Drive, and Photos hooks users into building years of un-migratable memories, creating an ultra-sticky, 80%+ margin recurring cloud subscription funnel once storage fills up.
- **Likely sources:** Alphabet Inc. annual report (Google Subscriptions, Platforms & Devices); Google One pricing tiers in India; IDC / Gartner consumer cloud storage reports
- **Biggest existing video:** "Jio FREE Google AI Pro Subscription 🔥 FREE 2TB Google Drive Storage & Gemini Pro ✅ Redeem Process" by KK World (2.6 lakh views, 13 months old)
- **YouTube search used:** `google one free storage business model` · strong videos (1 lakh+): 2
- ⚠️ Purely business-model teardown of freemium switching costs; zero sensitivity risk.

### 13. T09: Naye Rivals Aakar Bhi Asian Paints Ko Kyun Nahi Hara Paate?
- **Question:** How does Asian Paints defend its massive market share even when wealthy conglomerates launch rival paint brands?
- **Angle:** Asian Paints dominates Indian homes not because of paint chemistry alone, but because it bypassed wholesalers to put computerized tinting machines directly inside 70,000+ neighborhood hardware shops.
- **Likely sources:** Asian Paints FY26 annual report and investor presentations; Grasim (Birla Opus) / Berger Paints financial disclosures; CRISIL decorative paints industry reports
- **Biggest existing video:** "How Asian Paints Destroyed British Giants and Built a ₹30,000 Crore Empire? : Indian Monopolies EP 1" by Think School (6.9 lakh views, 60 months old)
- **YouTube search used:** `asian paints monopoly business model` · strong videos (1 lakh+): 4
- ⚠️ Frame competition from new entrants like Birla Opus objectively using market-share and dealer-reach disclosures.

### 14. T06: Reliance Aur Adani Data Centers Par Billions Kyun Laga Rahe?
- **Question:** Why are Reliance and Adani racing to build gigawatt-scale AI data centers across India?
- **Angle:** AI data centers consume colossal amounts of electricity and water, so Indian conglomerates with captive renewable power and coastal land can lease compute capacity to global tech giants at infrastructure-grade returns.
- **Why now:** In 2026, AdaniConneX anchored Google's 1 GW Vizag AI hub while Reliance partnered with Meta on a 168 MW Jamnagar AI center.
- **Likely sources:** Adani Enterprises / AdaniConneX investor disclosures; Reliance Industries FY26 annual report; MeitY and NITI Aayog India data center reports
- **Biggest existing video:** "Ambani & Adani's AI Data Centres Spark India's Growing WATER SCARCITY" by Think School (5.9 lakh views, 13 months old)
- **YouTube search used:** `india data center business reliance adani` · strong videos (1 lakh+): 4
- ⚠️ Focus strictly on grid capacity, renewable power pairing, and hyperscaler leases rather than political narratives.

### 15. T11: Gold Loan Companies Bina Credit Score Ke Loan Kaise Deti Hain?
- **Question:** How do gold loan NBFCs approve loans in minutes without checking your salary or CIBIL score?
- **Angle:** Gold loan NBFCs lend instantly without income proof because high-purity gold jewelry serves as liquid collateral with strict LTV caps and fast auction recovery rules.
- **Why now:** RBI's unified gold loan rules took effect on April 1, 2026, introducing tiered LTVs up to 85% for loans under ₹2.5 lakh and a 7-day gold return mandate.
- **Likely sources:** RBI Lending Against Gold and Silver Collateral Directions (2026); Muthoot Finance FY26 annual report; Manappuram Finance investor presentations
- **Biggest existing video:** "Gold Loan 2025 | Gold Loan Interest Rate" by XY- Axis Education (6.2 lakh views, 27 months old)
- **YouTube search used:** `gold loan company kaise kamati hai` · strong videos (1 lakh+): 1
- ⚠️ Explain RBI's 2026 auction and 7-day gold return rules clearly without giving borrowing advice.

### 16. T20: BCCI Duniya Ka Sabse Ameer Cricket Board Kaise Bana?
- **Question:** How did the BCCI build a ₹20,000+ crore war chest and end up funding most of world cricket?
- **Angle:** Because India generates over 70% of global cricket revenue through massive TV and digital ad eyeballs, the BCCI commands 38.5% of the ICC's annual surplus and sits on reserves exceeding ₹20,000 crore.
- **Why now:** After India won the 2026 T20 World Cup in Ahmedabad, the BCCI announced a record ₹131 crore reward for the squad alongside its 38.5% ICC surplus share.
- **Likely sources:** BCCI annual financial reports and AGM disclosures; ICC revenue distribution model (2024–2027 cycle); Sports industry reports on ICC T20 World Cup 2026 broadcast values
- **Biggest existing video:** "How BCCI Became Rich?" by Nitish Rajput (48.0 lakh views, 48 months old)
- **YouTube search used:** `bcci itna ameer kaise hai` · strong videos (1 lakh+): 4
- ⚠️ Keep strictly to public financial flows and media rights economics; avoid sports-politics commentary.

### 17. T24: Saal Mein Sirf 45 Din Mein Wedding Hotels Poore Saal Ka Kamate?
- **Question:** Why do wedding hotels charge 3x–4x normal rates on auspicious dates, and how does that shape their whole year?
- **Angle:** Luxury wedding resorts in cities like Udaipur and Goa earn disproportionate annual revenue by bundling rooms, banquet minimums, and vendor commissions during roughly 45 auspicious "saya" dates a year.
- **Likely sources:** IHCL (Taj) / EIH (Oberoi) / Chalet Hotels FY26 annual reports (RevPAR & banquet revenue); HVS Anarock Indian Hospitality Industry Overview; CAIT wedding season economic estimates
- **Biggest existing video:** "I Found A Wedding Destination Where Guests Get The Entire Resort!😱" by Curly Tales  (3.1 lakh views, 1 months old)
- **YouTube search used:** `destination wedding hotel business india` · strong videos (1 lakh+): 2
- ⚠️ Focus specifically on hotel RevPAR, saya-date pricing, and F&B banquet economics rather than generic wedding spend figures.

### 18. T25: IPL Ke Baad Kabaddi Aur Football Leagues Paisa Kaise Kamati?
- **Question:** Why can kabaddi and football leagues survive on Indian TV even when they can't match IPL's massive profits?
- **Angle:** Non-cricket leagues like PKL and ISL struggle to match IPL's gate and ad yields, so they rely on centralized broadcast pools, cost-controlled salary caps, and team owners treating franchises as brand marketing vehicles.
- **Likely sources:** Mashal Sports (PKL) / FSDL (ISL) financial filings; GroupM ESP India Sports Sponsorship Report; BARC regional sports viewership data
- **Biggest existing video:** "Indian Football's ₹275 Crore Collapse: The ISL Story" by The Business of Indian Sport (2.5 lakh views, 1 months old)
- **YouTube search used:** `pro kabaddi isl business model india` · strong videos (1 lakh+): 1
- ⚠️ Avoid predicting which specific league might fold; stick to reported P&L and sponsorship ratios.

### 19. T29: Google Aur Meta Apne Khud Ke AI Chips Kyun Bana Rahe Hain?
- **Question:** Why are Google, Meta, and Amazon spending billions to design their own AI chips instead of only buying from Nvidia?
- **Angle:** Paying Nvidia's 70%+ hardware margins eats into cloud profits, so Google, Amazon, and Meta design custom inference silicon (like TPUs) optimized for their own workloads to slash data-center power and chip costs.
- **Why now:** In 2026, hyperscaler concentration risks and reports of major AI labs testing Google TPUs pressured Nvidia's near-monopoly alongside US Senate scrutiny.
- **Likely sources:** Alphabet / Nvidia FY26 10-K filings and gross margin disclosures; US Senate Banking Committee testimony coverage on Nvidia (2026); SemiAnalysis / Gartner AI accelerator market reports
- **Biggest existing video:** "How Nvidia GPUs Compare To Google’s And Amazon’s AI Chips" by CNBC (23.1 lakh views, 12 months old)
- **YouTube search used:** `google tpu vs nvidia gpu business model` · strong videos (1 lakh+): 2
- ⚠️ Keep to public financial filings and hardware economics; avoid stock valuation commentary on Nvidia or Alphabet.

### 20. T39: Cafe Mein Medium Coffee Bechna Sirf Ek Trick Hai? Decoy Effect
- **Question:** Why do cafes and streaming apps offer a middle plan that almost nobody wants to buy?
- **Angle:** Cafes and SaaS tools deliberately place a poorly priced "middle" tier close to the expensive option so your brain compares the two and picks the higher-margin upgrade as a "smart deal."
- **Likely sources:** Behavioral economics literature (Dan Ariely / Kahneman & Tversky asymmetric dominance studies); Tata Starbucks / Jubilant FoodWorks menu & combo pricing examples; SaaS pricing tier benchmarks
- **Biggest existing video:** "The "Decoy Effect": How Menus Trick You Into Spending More" by Bob Invests (94,212 views, 11 months old)
- **YouTube search used:** `decoy pricing effect cafe business trick` · strong videos (1 lakh+): 0
- ⚠️ Ensure examples of menus/tiers are framed as textbook behavioral pricing illustrations, not hidden-fraud claims.

### 21. T12: Credit Card Par 5% Cashback Ka Paisa Aakhir Kaun Deta Hai?
- **Question:** Who actually funds the 5% cashbacks and free airport benefits on co-branded credit cards?
- **Angle:** Every 5% co-branded cashback is quietly subsidized by merchant discount fees, brand marketing budgets, annual card fees, and high-interest revolvers who miss due dates.
- **Likely sources:** RBI credit card and merchant acquiring statistics; SBI Cards FY26 annual report and investor decks; NPCI RuPay credit card on UPI data
- **Biggest existing video:** "flipkart axis bank credit card cashback not received | flipkart axis bank credit card cashback" by IT Masti (38,261 views, 20 months old)
- **YouTube search used:** `credit card cashback ka paisa kaun deta hai` · strong videos (1 lakh+): 0
- ⚠️ Focus on the payment network money flow (issuer, acquirer, brand, network) rather than recommending specific cards.

### 22. T13: No-Cost EMI Sach Mein Free Hoti Hai Ya Koi Aur Bharta Hai?
- **Question:** How does "No-Cost EMI" work if banks never lend money for free?
- **Angle:** "No-Cost EMI" isn't interest-free lending—the brand or retailer pays the bank an upfront subvention discount in exchange for higher product prices and bigger cart sizes, plus GST applies on the interest component.
- **Likely sources:** RBI guidelines on zero-percent EMI schemes and Key Fact Statements (KFS); Major bank / NBFC consumer durable loan disclosures; CBIC GST rules on EMI interest charges
- **Biggest existing video:** "No Cost EMI Trap @NitishRajput" by Nitish Rajput Snippet (10.4 lakh views, 2 months old)
- **YouTube search used:** `no cost emi kaise kaam karta hai` · strong videos (1 lakh+): 5
- ⚠️ Keep purely explanatory on how subvention math and GST work; avoid telling viewers which payment option to pick.

### 23. T19: Coldplay Se Diljit Tak: India Mein Concerts Ka Business Model
- **Question:** How do concert promoters and ticketing apps actually make money from stadium music tours in India?
- **Angle:** Mega-concerts rarely profit from ticket sales alone—platforms, promoters, and venues split convenience fees, dynamic ticket tiers, brand sponsorships, and F&B commissions while fighting for exclusive artist lock-ins.
- **Why now:** India's live entertainment sector turned into a fierce duopoly war in 2025–2026 between BookMyShow and Zomato's District app.
- **Likely sources:** Eternal (Zomato District) disclosures on Paytm Insider ₹2,048 Cr acquisition; Bigtree Entertainment (BookMyShow) financial filings; EY-FICCI live events & experiential economy report
- **Biggest existing video:** "BookMyShow Founder: Reality of Concert, Coldplay, Artist, Business Model & India | FO358 Raj Shamani" by Raj Shamani (3.5 lakh views, 18 months old)
- **YouTube search used:** `concert business model india bookmyshow district` · strong videos (1 lakh+): 2
- ⚠️ Mention ticketing queues and secondary resale issues factually without alleging wrongdoing by platforms.

### 24. T01: Blinkit 10-Minute Delivery Mein Paisa Kaise Kamata Hai?
- **Question:** How do 10-minute delivery apps like Blinkit and Zepto actually make money when delivery is cheap or free?
- **Angle:** Quick commerce apps survive sub-10-minute delivery not on delivery fees, but on high-margin brand ads inside search results, private labels, and dense dark-store inventory turns.
- **Why now:** Quick commerce expanded aggressively into electronics, beauty, and D2C categories in 2026 while shifting focus to EBITDA profitability.
- **Likely sources:** Eternal (Zomato) FY26 annual report and shareholder letters; Swiggy FY26 annual report and investor presentations; Redseer / Bain India e-retail reports
- **Biggest existing video:** "Blinkit Dark Store Franchise🔥How to apply for blinkit franchise, Blinkit franchise business 2025" by Kamao Aur Kamane Do (3.1 lakh views, 13 months old)
- **YouTube search used:** `blinkit business model kaise kamata hai` · strong videos (1 lakh+): 2
- ⚠️ Avoid speculating on unpublished dark-store unit economics of private players like Zepto without cited investor disclosures.

### 25. T14: Insurance Companies Claim Dene Ke Baad Bhi Profit Kaise Kamati?
- **Question:** How do health and motor insurance companies stay profitable even when they pay out thousands of crores in claims?
- **Angle:** Insurers don't rely only on underwriting profits—they invest pooled premiums ("float") in long-term bonds and equities while pricing deductibles, co-pays, and no-claim bonuses to manage payout ratios.
- **Likely sources:** IRDAI Annual Report (incurred claim ratios and investment income); Star Health / ICICI Lombard FY26 annual reports; General Insurance Council India data
- **Biggest existing video:** "Health Insurance In India" by Nitish Rajput (26.2 lakh views, 50 months old)
- **YouTube search used:** `insurance company profit kaise kamati hai` · strong videos (1 lakh+): 4
- ⚠️ Use official IRDAI Incurred Claim Ratio (ICR) and Claim Settlement Ratio definitions accurately.

### 26. T03: PVR Ticket Se Zyada Popcorn Se Kaise Kamata Hai?
- **Question:** Why does popcorn cost almost as much as a movie ticket at multiplexes like PVR INOX?
- **Angle:** Multiplexes split nearly half of ticket sales with film distributors, so high-margin popcorn, beverages, and pre-movie ads generate most of their operating profit.
- **Why now:** PVR INOX hit record average ticket prices near ₹298 and record F&B spend per head above ₹150 in 2026.
- **Likely sources:** PVR INOX FY26 and Q2 FY27 investor presentations; PVR INOX annual report; FICCI-EY Media & Entertainment report
- **Biggest existing video:** "Cinema Hall Me Popcorn Itnaa Jyadaa Mehnga Kyu hai? Movie Theatres Business Model" by Kaushik STORIES (27,349 views, 40 months old)
- **YouTube search used:** `pvr popcorn itna mehenga kyun hota hai` · strong videos (1 lakh+): 0
- ⚠️ Frame cinema snack pricing as real-estate and distributor-split economics rather than consumer outrage.

### 27. T36: ₹12,000 Ke Budget Phones Par Companies Profit Kaise Kamati Hain?
- **Question:** How do smartphone companies sell ₹12,000 feature-packed phones at near-cost and still make money?
- **Angle:** Budget Android brands sell ₹12,000 phones at razor-thin hardware margins and make up the difference by charging app developers for pre-installed apps and running lock-screen ad networks like Glance.
- **Likely sources:** Xiaomi Corporation annual report (Internet Services vs Smartphone gross margins); Counterpoint Research / IDC India smartphone market share reports; InMobi (Glance) public revenue & lock-screen reach disclosures
- **Biggest existing video:** "Mobile Banane Wali Company Kaise Paisa Kamati hai | How Earns Smartphone Brand" by Ankit Ankk (33 views, 52 months old)
- **YouTube search used:** `budget smartphone companies profit kaise kamati hai` · strong videos (1 lakh+): 0
- ⚠️ Use Xiaomi's own public margin split between hardware and Internet Services as the clean anchor.

### 28. T07: Private Hospitals Ka Bill Itna Zyada Kyun Aata Hai?
- **Question:** How do private hospital chains price treatments, and why do hospital bills jump when you have insurance?
- **Angle:** Corporate hospitals run on heavy fixed capex per bed and high consumables billing, using shorter patient stays (ALOS) and high-margin surgeries to cover expensive medical equipment and real estate.
- **Likely sources:** Apollo Hospitals / Max Healthcare / Fortis FY26 annual reports; IRDAI health insurance claim statistics; NATHEALTH / PwC India healthcare reports
- **Biggest existing video:** "Private Hospital लूटे तो कैसे करें उनकी शिकायत||हॉस्पिटल||MBBS ||Doctor|Hospital" by Study with Dr.Abhishek (56,022 views, 49 months old)
- **YouTube search used:** `private hospital bill itna mehenga kyun` · strong videos (1 lakh+): 0
- ⚠️ Sensitive topic: stick strictly to public ARPOB, occupancy, and insurance billing data; avoid medical negligence allegations.

### 29. T34: EV Battery Sasti Hone Par Bhi Electric Cars Mehngi Kyun Hain?
- **Question:** Why do electric cars in India still cost more upfront than petrol cars even though battery prices have fallen globally?
- **Angle:** Even as global lithium cell prices drop, Indian EVs carry high upfront costs due to imported cell dependence, GST/battery-pack thermal engineering, and higher insurance—pushing Tata and rivals toward Battery-as-a-Service (BaaS) pricing.
- **Why now:** India crossed 300,000 annual passenger EV registrations in 2026 as Tata's BaaS, Mahindra's born-electric SUVs, and Maruti's e Vitara reshaped competition.
- **Likely sources:** Vahan EV registration statistics (crossing 300,000 annual passenger EVs in 2026); Tata Motors / Mahindra & Mahindra EV investor presentations; BloombergNEF lithium-ion battery pack price survey
- **Biggest existing video:** "Electric Cars सस्ती होंगी? 😱 2027 में EV की कीमतों में आएगी बड़ी गिरावट? |#evcars#evsales#evindia " by WheelGyaan  (20,062 views, 0 months old)
- **YouTube search used:** `electric car itni mehengi kyun hai india` · strong videos (1 lakh+): 0
- ⚠️ Explain BaaS (renting the battery per km) clearly so viewers see how upfront prices drop on paper.

### 30. T44: Saste Annual Gym Memberships Ka Asli Business Model Kya Hai?
- **Question:** How can gyms offer cheap annual memberships with trainers and AC when rent is so expensive?
- **Angle:** Gyms sell 2x to 3x more annual memberships than their floor can actually hold, relying on the statistical certainty that New Year resolution sign-ups stop showing up by March—turning unused memberships into pure margin.
- **Likely sources:** Cult.fit / Talwalkars historical fitness industry unit economics disclosures; Deloitte / IHRSA global & Indian fitness market utilization benchmarks; Consumer psychology research on "paying not to go to the gym" (DellaVigna & Malmendier)
- **Biggest existing video:** "GYM मालिक हर महीने लाखों कैसे कमाता है? The Economics of Gym —" by Money Code (6.0 lakh views, 2 months old)
- **YouTube search used:** `gym membership business model kaise kamata hai` · strong videos (1 lakh+): 4
- ⚠️ Purely unit-economics and behavioral economics explainer; avoid criticizing any single gym brand.
