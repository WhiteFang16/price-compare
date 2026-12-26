// Builds ONE Google Form for the training survey, so there is a single link to share.
// Everybody answers Part A (a few quick questions). Then they pick a set number and answer that
// set's 10 pair questions, and the form submits when the set ends.
//
// HOW TO USE
// 1. Go to https://script.google.com and click "New project".
// 2. Delete the code in the editor, paste this whole file, and click Save.
// 3. In the function dropdown choose "buildForm" and click Run. Approve the permission prompts
//    (the script creates one form and one spreadsheet in your own Google Drive).
// 4. Open View > Logs for the link to send. Responses go to the new spreadsheet.
// 5. TEST FIRST in an incognito window: pick Set 1 and check that the form shows only that
//    set's 10 questions and then submits (it must not carry on into Set 2). Then delete the
//    test rows from the spreadsheet and the test responses in the form's Responses tab.
// 6. Give each person a set number (1 to 8), going round in turn, so every set gets
//    answers. Share ONLY the "LINK TO SEND". Never share the edit link or the spreadsheet link.

const DESCRIPTION = "A short survey (about 3 minutes) on how much price, ratings and reviews matter when you shop online. The two written questions are optional. Think of any everyday product you buy online. It is for a student project that compares prices and ratings. No name or email is collected and there are no right answers: just say what you would really do. If a question's choices don't fit you, pick Other and type your own answer.";
const QUESTIONS = [
 {
  "id": "Q01",
  "kind": "habit",
  "title": "Q01 · When you shop online, what usually decides what you buy?",
  "help": "Pick the closest one.",
  "choices": [
   "Mostly the lowest price",
   "Mostly the highest rating",
   "A balance of price and rating",
   "Mostly brand or habit"
  ]
 },
 {
  "id": "Q02",
  "kind": "topfactor",
  "title": "Q02 · For each price range: when you choose between products, what matters MOST to you?",
  "help": "Pick one for each row.",
  "choices": [],
  "rows": [
   "Under ₹100",
   "₹100 to ₹1,000",
   "₹1,000 to ₹5,000",
   "Above ₹5,000"
  ],
  "columns": [
   "Price",
   "Star rating",
   "Number of reviews",
   "Something else (brand, delivery...)"
  ]
 },
 {
  "id": "Q03",
  "kind": "floorgrid",
  "title": "Q03 · For each price range: what is the LOWEST star rating you would still be willing to buy?",
  "help": "Assume the product has plenty of reviews and is the cheapest one. Below which rating would you skip it?",
  "choices": [],
  "rows": [
   "Under ₹100",
   "₹100 to ₹1,000",
   "₹1,000 to ₹5,000",
   "Above ₹5,000"
  ],
  "columns": [
   "1.5 or lower",
   "2.0",
   "2.5",
   "3.0",
   "3.5",
   "4.0",
   "4.5 or higher"
  ]
 },
 {
  "id": "Q04",
  "kind": "reviewcount",
  "title": "Q04 · How many reviews does a product need before you trust its star rating?",
  "help": "Pick the closest one, or choose Other to type a number.",
  "choices": [
   "5 or fewer",
   "10",
   "25",
   "50",
   "100",
   "250",
   "500",
   "1,000 or more",
   "I don't look at the number of reviews"
  ]
 },
 {
  "id": "Q05",
  "kind": "comment",
  "title": "Q05 · Think of the last thing you bought online for more than ₹1,000. What made you pick that one over the others? (optional)",
  "help": "Anything: the price, the reviews, the brand, a friend's advice, how it looked.",
  "choices": []
 },
 {
  "id": "Q06",
  "kind": "comment",
  "title": "Q06 · Is there anything else that decides what you buy that these questions missed? (optional)",
  "help": "Delivery time, return policy, seller, packaging, a sale...",
  "choices": []
 }
];     // Part A
const PARTS = {
 "Q01": "Part A: about you as a shopper"
};             // question id where each part starts -> part title
const SETS = [
 {
  "set": 1,
  "questions": [
   {
    "pid": "P001",
    "title": "[P001] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹69 + ₹20 delivery = ₹89 total, rated 3.8★ from 2,071 reviews",
     "Brand B: ₹56 + ₹20 delivery = ₹76 total, no ratings yet",
     "No clear preference"
    ]
   },
   {
    "pid": "P002",
    "title": "[P002] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹180 + ₹40 delivery = ₹220 total, rated 3.6★ from 111 reviews",
     "Brand B: ₹245 + ₹40 delivery = ₹285 total, rated 4.0★ from 286 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P003",
    "title": "[P003] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹82 + free delivery = ₹82 total, rated 3.8★ from 1,815 reviews",
     "Brand B: ₹97 + free delivery = ₹97 total, rated 4.4★ from 2,639 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P004",
    "title": "[P004] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹4,600 + free delivery = ₹4,600 total, rated 4.6★ from 23 reviews",
     "Brand B: ₹3,950 + free delivery = ₹3,950 total, rated 3.9★ from 5,171 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P005",
    "title": "[P005] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹8,000 + free delivery = ₹8,000 total, rated 4.0★ from 7,075 reviews",
     "Brand B: ₹6,000 + free delivery = ₹6,000 total, rated 3.3★ from 7,553 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P006",
    "title": "[P006] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹1,025 + free delivery = ₹1,025 total, rated 3.6★ from 2,360 reviews",
     "Brand B: ₹1,225 + free delivery = ₹1,225 total, rated 4.2★ from 33 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P007",
    "title": "[P007] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹9,700 + free delivery = ₹9,700 total, rated 3.8★ from 1,448 reviews",
     "Brand B: ₹10,700 + free delivery = ₹10,700 total, rated 4.2★ from 1,559 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P008",
    "title": "[P008] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹1,200 + free delivery = ₹1,200 total, rated 4.2★ from 1,638 reviews",
     "Brand B: ₹735 + free delivery = ₹735 total, rated 4.2★ from 1,638 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P009",
    "title": "[P009] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹56 + ₹20 delivery = ₹76 total, no ratings yet",
     "Brand B: ₹69 + ₹20 delivery = ₹89 total, rated 3.8★ from 2,071 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P010",
    "title": "[P010] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹550 + free delivery = ₹550 total, rated 2.7★ from 114 reviews",
     "Brand B: ₹625 + free delivery = ₹625 total, rated 3.3★ from 245 reviews",
     "No clear preference"
    ]
   }
  ]
 },
 {
  "set": 2,
  "questions": [
   {
    "pid": "P011",
    "title": "[P011] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹9,500 + free delivery = ₹9,500 total, rated 4.0★ from 1,037 reviews",
     "Brand B: ₹7,000 + free delivery = ₹7,000 total, rated 3.1★ from 129 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P012",
    "title": "[P012] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹8,400 + free delivery = ₹8,400 total, no ratings yet",
     "Brand B: ₹10,400 + free delivery = ₹10,400 total, rated 4.0★ from 1,996 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P013",
    "title": "[P013] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹215 + free delivery = ₹215 total, rated 4.4★ from 2,467 reviews",
     "Brand B: ₹185 + free delivery = ₹185 total, rated 4.8★ from 30 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P014",
    "title": "[P014] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹585 + free delivery = ₹585 total, rated 2.3★ from 2,140 reviews",
     "Brand B: ₹700 + free delivery = ₹700 total, rated 2.7★ from 922 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P015",
    "title": "[P015] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹1,875 + free delivery = ₹1,875 total, rated 3.6★ from 529 reviews",
     "Brand B: ₹3,325 + free delivery = ₹3,325 total, rated 4.3★ from 4,269 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P016",
    "title": "[P016] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹70 + free delivery = ₹70 total, rated 3.8★ from 1,965 reviews",
     "Brand B: ₹79 + free delivery = ₹79 total, rated 4.5★ from 9 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P017",
    "title": "[P017] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹58 + ₹20 delivery = ₹78 total, rated 4.0★ from 5,546 reviews",
     "Brand B: ₹36 + ₹20 delivery = ₹56 total, rated 3.2★ from 1,023 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P018",
    "title": "[P018] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹2,200 + free delivery = ₹2,200 total, rated 4.2★ from 2,283 reviews",
     "Brand B: ₹3,325 + free delivery = ₹3,325 total, rated 3.1★ from 731 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P019",
    "title": "[P019] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹7,000 + free delivery = ₹7,000 total, rated 3.1★ from 129 reviews",
     "Brand B: ₹9,500 + free delivery = ₹9,500 total, rated 4.0★ from 1,037 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P020",
    "title": "[P020] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹1,750 + free delivery = ₹1,750 total, rated 3.5★ from 304 reviews",
     "Brand B: ₹2,425 + free delivery = ₹2,425 total, rated 4.2★ from 2,760 reviews",
     "No clear preference"
    ]
   }
  ]
 },
 {
  "set": 3,
  "questions": [
   {
    "pid": "P021",
    "title": "[P021] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹2,650 + free delivery = ₹2,650 total, rated 4.4★ from 1,615 reviews",
     "Brand B: ₹2,975 + free delivery = ₹2,975 total, rated 5.0★ from 30 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P022",
    "title": "[P022] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹7,000 + free delivery = ₹7,000 total, no ratings yet",
     "Brand B: ₹8,700 + free delivery = ₹8,700 total, rated 4.6★ from 5,383 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P023",
    "title": "[P023] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹71 + free delivery = ₹71 total, rated 2.3★ from 1,076 reviews",
     "Brand B: ₹93 + free delivery = ₹93 total, rated 3.0★ from 739 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P024",
    "title": "[P024] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹22,700 + free delivery = ₹22,700 total, rated 4.7★ from 1,035 reviews",
     "Brand B: ₹13,500 + free delivery = ₹13,500 total, rated 4.7★ from 1,035 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P025",
    "title": "[P025] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹87 + ₹40 delivery = ₹127 total, rated 3.9★ from 1,856 reviews",
     "Brand B: ₹100 + ₹40 delivery = ₹140 total, rated 4.6★ from 110 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P026",
    "title": "[P026] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹6,800 + free delivery = ₹6,800 total, rated 4.1★ from 119 reviews",
     "Brand B: ₹8,600 + free delivery = ₹8,600 total, rated 4.6★ from 107 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P027",
    "title": "[P027] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹3,000 + free delivery = ₹3,000 total, rated 3.6★ from 4,065 reviews",
     "Brand B: ₹3,875 + free delivery = ₹3,875 total, rated 4.2★ from 5,781 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P028",
    "title": "[P028] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹100 + ₹20 delivery = ₹120 total, rated 3.6★ from 1,477 reviews",
     "Brand B: ₹125 + ₹20 delivery = ₹145 total, rated 4.4★ from 31 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P029",
    "title": "[P029] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹215 + ₹40 delivery = ₹255 total, rated 3.0★ from 502 reviews",
     "Brand B: ₹315 + ₹40 delivery = ₹355 total, rated 3.6★ from 149 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P030",
    "title": "[P030] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹100 + ₹40 delivery = ₹140 total, rated 4.6★ from 110 reviews",
     "Brand B: ₹87 + ₹40 delivery = ₹127 total, rated 3.9★ from 1,856 reviews",
     "No clear preference"
    ]
   }
  ]
 },
 {
  "set": 4,
  "questions": [
   {
    "pid": "P031",
    "title": "[P031] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹12,700 + free delivery = ₹12,700 total, rated 3.6★ from 408 reviews",
     "Brand B: ₹10,200 + free delivery = ₹10,200 total, rated 3.0★ from 931 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P032",
    "title": "[P032] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹1,675 + free delivery = ₹1,675 total, rated 3.9★ from 694 reviews",
     "Brand B: ₹2,075 + free delivery = ₹2,075 total, rated 4.5★ from 13 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P033",
    "title": "[P033] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹4,850 + free delivery = ₹4,850 total, rated 4.4★ from 4,006 reviews",
     "Brand B: ₹7,200 + free delivery = ₹7,200 total, rated 3.3★ from 770 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P034",
    "title": "[P034] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹860 + free delivery = ₹860 total, rated 4.3★ from 2,665 reviews",
     "Brand B: ₹1,075 + free delivery = ₹1,075 total, rated 4.7★ from 31 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P035",
    "title": "[P035] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹4,050 + free delivery = ₹4,050 total, rated 3.1★ from 545 reviews",
     "Brand B: ₹3,550 + free delivery = ₹3,550 total, rated 2.4★ from 4,562 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P036",
    "title": "[P036] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹120 + free delivery = ₹120 total, rated 3.8★ from 1,894 reviews",
     "Brand B: ₹95 + free delivery = ₹95 total, rated 3.4★ from 375 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P037",
    "title": "[P037] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹79 + ₹40 delivery = ₹119 total, rated 4.0★ from 2,024 reviews",
     "Brand B: ₹60 + ₹40 delivery = ₹100 total, no ratings yet",
     "No clear preference"
    ]
   },
   {
    "pid": "P038",
    "title": "[P038] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹7,400 + free delivery = ₹7,400 total, rated 4.9★ from 144 reviews",
     "Brand B: ₹6,600 + free delivery = ₹6,600 total, rated 4.4★ from 237 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P039",
    "title": "[P039] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹44 + ₹20 delivery = ₹64 total, rated 4.3★ from 899 reviews",
     "Brand B: ₹34 + ₹20 delivery = ₹54 total, rated 3.8★ from 2,405 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P040",
    "title": "[P040] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹2,075 + free delivery = ₹2,075 total, rated 4.5★ from 13 reviews",
     "Brand B: ₹1,675 + free delivery = ₹1,675 total, rated 3.9★ from 694 reviews",
     "No clear preference"
    ]
   }
  ]
 },
 {
  "set": 5,
  "questions": [
   {
    "pid": "P041",
    "title": "[P041] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹7,400 + free delivery = ₹7,400 total, no ratings yet",
     "Brand B: ₹8,500 + free delivery = ₹8,500 total, rated 4.7★ from 3,313 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P042",
    "title": "[P042] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹3,675 + free delivery = ₹3,675 total, rated 3.9★ from 13 reviews",
     "Brand B: ₹3,250 + free delivery = ₹3,250 total, rated 3.7★ from 815 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P043",
    "title": "[P043] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹45 + ₹20 delivery = ₹65 total, rated 2.7★ from 103 reviews",
     "Brand B: ₹78 + free delivery = ₹78 total, rated 3.4★ from 4,370 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P044",
    "title": "[P044] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹415 + free delivery = ₹415 total, rated 4.1★ from 704 reviews",
     "Brand B: ₹485 + free delivery = ₹485 total, rated 4.7★ from 15 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P045",
    "title": "[P045] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹80 + ₹40 delivery = ₹120 total, rated 4.4★ from 126 reviews",
     "Brand B: ₹105 + ₹40 delivery = ₹145 total, rated 4.8★ from 999 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P046",
    "title": "[P046] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹31 + ₹40 delivery = ₹71 total, rated 2.7★ from 197 reviews",
     "Brand B: ₹48 + ₹40 delivery = ₹88 total, rated 3.1★ from 586 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P047",
    "title": "[P047] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹460 + free delivery = ₹460 total, rated 4.2★ from 370 reviews",
     "Brand B: ₹700 + free delivery = ₹700 total, rated 4.2★ from 370 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P048",
    "title": "[P048] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹825 + free delivery = ₹825 total, rated 3.1★ from 6,868 reviews",
     "Brand B: ₹1,275 + free delivery = ₹1,275 total, rated 3.7★ from 7,827 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P049",
    "title": "[P049] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹78 + free delivery = ₹78 total, rated 3.4★ from 4,370 reviews",
     "Brand B: ₹45 + ₹20 delivery = ₹65 total, rated 2.7★ from 103 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P050",
    "title": "[P050] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹7,600 + free delivery = ₹7,600 total, rated 2.9★ from 2,905 reviews",
     "Brand B: ₹9,100 + free delivery = ₹9,100 total, rated 3.8★ from 436 reviews",
     "No clear preference"
    ]
   }
  ]
 },
 {
  "set": 6,
  "questions": [
   {
    "pid": "P051",
    "title": "[P051] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹86 + free delivery = ₹86 total, rated 4.3★ from 6,656 reviews",
     "Brand B: ₹74 + free delivery = ₹74 total, rated 3.5★ from 498 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P052",
    "title": "[P052] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹1,025 + free delivery = ₹1,025 total, rated 2.5★ from 523 reviews",
     "Brand B: ₹1,225 + free delivery = ₹1,225 total, rated 3.2★ from 590 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P053",
    "title": "[P053] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹9,700 + free delivery = ₹9,700 total, rated 3.4★ from 403 reviews",
     "Brand B: ₹8,700 + free delivery = ₹8,700 total, rated 3.0★ from 122 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P054",
    "title": "[P054] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹400 + free delivery = ₹400 total, rated 3.9★ from 380 reviews",
     "Brand B: ₹605 + free delivery = ₹605 total, rated 4.5★ from 225 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P055",
    "title": "[P055] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹60 + free delivery = ₹60 total, rated 4.2★ from 2,625 reviews",
     "Brand B: ₹76 + free delivery = ₹76 total, rated 4.6★ from 33 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P056",
    "title": "[P056] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹120 + ₹40 delivery = ₹160 total, rated 4.1★ from 308 reviews",
     "Brand B: ₹155 + ₹40 delivery = ₹195 total, rated 4.3★ from 26 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P057",
    "title": "[P057] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹2,000 + free delivery = ₹2,000 total, no ratings yet",
     "Brand B: ₹3,075 + free delivery = ₹3,075 total, rated 4.6★ from 7,975 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P058",
    "title": "[P058] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹10,300 + free delivery = ₹10,300 total, rated 3.9★ from 1,198 reviews",
     "Brand B: ₹14,000 + free delivery = ₹14,000 total, rated 4.4★ from 2,380 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P059",
    "title": "[P059] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹17,400 + free delivery = ₹17,400 total, rated 3.3★ from 94 reviews",
     "Brand B: ₹12,700 + free delivery = ₹12,700 total, rated 4.1★ from 1,402 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P060",
    "title": "[P060] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹8,700 + free delivery = ₹8,700 total, rated 3.0★ from 122 reviews",
     "Brand B: ₹9,700 + free delivery = ₹9,700 total, rated 3.4★ from 403 reviews",
     "No clear preference"
    ]
   }
  ]
 },
 {
  "set": 7,
  "questions": [
   {
    "pid": "P061",
    "title": "[P061] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹100 + ₹40 delivery = ₹140 total, rated 4.3★ from 5,628 reviews",
     "Brand B: ₹73 + ₹40 delivery = ₹113 total, no ratings yet",
     "No clear preference"
    ]
   },
   {
    "pid": "P062",
    "title": "[P062] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹3,500 + free delivery = ₹3,500 total, rated 4.7★ from 35 reviews",
     "Brand B: ₹3,100 + free delivery = ₹3,100 total, rated 4.3★ from 426 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P063",
    "title": "[P063] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹140 + ₹40 delivery = ₹180 total, rated 4.5★ from 381 reviews",
     "Brand B: ₹90 + ₹40 delivery = ₹130 total, rated 3.7★ from 212 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P064",
    "title": "[P064] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹8,600 + free delivery = ₹8,600 total, rated 4.5★ from 23 reviews",
     "Brand B: ₹6,700 + free delivery = ₹6,700 total, rated 3.9★ from 1,725 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P065",
    "title": "[P065] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹900 + free delivery = ₹900 total, rated 3.8★ from 7,335 reviews",
     "Brand B: ₹825 + free delivery = ₹825 total, rated 3.2★ from 269 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P066",
    "title": "[P066] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹73 + ₹40 delivery = ₹113 total, no ratings yet",
     "Brand B: ₹100 + ₹40 delivery = ₹140 total, rated 4.3★ from 5,628 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P067",
    "title": "[P067] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹40 + ₹20 delivery = ₹60 total, rated 3.6★ from 303 reviews",
     "Brand B: ₹48 + ₹20 delivery = ₹68 total, rated 4.4★ from 183 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P068",
    "title": "[P068] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹7,900 + free delivery = ₹7,900 total, rated 4.1★ from 2,978 reviews",
     "Brand B: ₹9,900 + free delivery = ₹9,900 total, rated 4.8★ from 3,536 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P069",
    "title": "[P069] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹1,325 + free delivery = ₹1,325 total, rated 2.8★ from 170 reviews",
     "Brand B: ₹1,100 + free delivery = ₹1,100 total, rated 2.3★ from 151 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P070",
    "title": "[P070] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹44 + free delivery = ₹44 total, rated 4.0★ from 627 reviews",
     "Brand B: ₹33 + free delivery = ₹33 total, rated 4.0★ from 627 reviews",
     "No clear preference"
    ]
   }
  ]
 },
 {
  "set": 8,
  "questions": [
   {
    "pid": "P071",
    "title": "[P071] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹70 + ₹40 delivery = ₹110 total, no ratings yet",
     "Brand B: ₹81 + ₹40 delivery = ₹121 total, rated 3.9★ from 7,503 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P072",
    "title": "[P072] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹4,575 + free delivery = ₹4,575 total, rated 3.5★ from 1,127 reviews",
     "Brand B: ₹3,125 + free delivery = ₹3,125 total, rated 4.6★ from 4,415 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P073",
    "title": "[P073] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹9,000 + free delivery = ₹9,000 total, rated 3.9★ from 937 reviews",
     "Brand B: ₹10,300 + free delivery = ₹10,300 total, rated 4.4★ from 207 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P074",
    "title": "[P074] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹2,450 + free delivery = ₹2,450 total, rated 4.4★ from 3,342 reviews",
     "Brand B: ₹2,775 + free delivery = ₹2,775 total, rated 4.6★ from 39 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P075",
    "title": "[P075] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹4,400 + free delivery = ₹4,400 total, rated 4.4★ from 438 reviews",
     "Brand B: ₹2,925 + free delivery = ₹2,925 total, rated 4.0★ from 2,623 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P076",
    "title": "[P076] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹78 + ₹20 delivery = ₹98 total, rated 4.2★ from 2,037 reviews",
     "Brand B: ₹66 + ₹20 delivery = ₹86 total, rated 5.0★ from 27 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P077",
    "title": "[P077] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹170 + free delivery = ₹170 total, rated 4.1★ from 4,591 reviews",
     "Brand B: ₹130 + free delivery = ₹130 total, rated 3.5★ from 804 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P078",
    "title": "[P078] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹3,725 + free delivery = ₹3,725 total, rated 3.6★ from 5,259 reviews",
     "Brand B: ₹6,700 + free delivery = ₹6,700 total, rated 4.3★ from 1,537 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P079",
    "title": "[P079] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹2,775 + free delivery = ₹2,775 total, rated 4.6★ from 39 reviews",
     "Brand B: ₹2,450 + free delivery = ₹2,450 total, rated 4.4★ from 3,342 reviews",
     "No clear preference"
    ]
   },
   {
    "pid": "P080",
    "title": "[P080] Which one would you buy?",
    "help": "Same product, same size. Pick the one you would actually buy. Prices are in rupees and the delivery fee is added to the price.",
    "choices": [
     "Brand A: ₹385 + free delivery = ₹385 total, rated 2.7★ from 4,033 reviews",
     "Brand B: ₹280 + ₹40 delivery = ₹320 total, rated 2.3★ from 111 reviews",
     "No clear preference"
    ]
   }
  ]
 }
];

function buildForm() {
  const form = FormApp.create('How much do ratings matter when you shop? (survey)');
  form.setDescription(DESCRIPTION);
  form.setCollectEmail(false);
  form.setLimitOneResponsePerUser(false);
  form.setAllowResponseEdits(false);
  form.setShowLinkToRespondAgain(false);
  form.setProgressBar(true);
  form.setConfirmationMessage('Thank you! Your answers help tune a shopping price-comparison project.');

  QUESTIONS.forEach(function (q, i) {
    const part = PARTS[q.id];
    if (part) {
      if (i === 0) {
        form.addSectionHeaderItem().setTitle(part);
      } else {
        form.addPageBreakItem().setTitle(part);
      }
    }
    if (q.kind === 'comment') {
      form.addParagraphTextItem().setTitle(q.title).setHelpText(q.help).setRequired(false);
    } else if (q.rows) {                                           // a grid
      form.addGridItem().setTitle(q.title).setHelpText(q.help)
          .setRows(q.rows).setColumns(q.columns).setRequired(true);
    } else {
      const item = form.addMultipleChoiceItem()
          .setTitle(q.title)
          .setHelpText(q.help)
          .setChoiceValues(q.choices)
          .setRequired(true);
      if (q.kind !== 'habit') item.showOtherOption(true);      // lets people type their own answer
    }
  });

  form.addPageBreakItem().setTitle('Part B: choose between products')
      .setHelpText('Pick the set number you were given. If you were not given one, pick any.');
  const picker = form.addListItem();
  picker.setTitle('Which set number are you answering?').setRequired(true);

  const pages = SETS.map(function (def) {
    const page = form.addPageBreakItem();
    page.setTitle('Set ' + def.set)
        .setHelpText('Pick the one you would actually buy. Prices are in rupees; the delivery fee is added to the price.');
    page.setGoToPage(FormApp.PageNavigationType.SUBMIT);
    def.questions.forEach(function (q) {
      form.addMultipleChoiceItem()
          .setTitle(q.title)
          .setHelpText(q.help)
          .setChoiceValues(q.choices)
          .setRequired(true);
    });
    return page;
  });
  picker.setChoices(pages.map(function (page, i) {
    return picker.createChoice('Set ' + SETS[i].set, page);
  }));

  const ss = SpreadsheetApp.create('Training survey responses');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
  Logger.log('LINK TO SEND: ' + form.getPublishedUrl());
  Logger.log('Edit the form: ' + form.getEditUrl());
  Logger.log('Responses spreadsheet: ' + ss.getUrl());
}
