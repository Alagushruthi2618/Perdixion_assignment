import requests
import json

# URL of your local FastAPI endpoint
URL = "http://127.0.0.1:8000/analyze_call"

# List of 10 sample Hinglish transcripts (replace with actual transcripts)
transcripts = [
    "Agent: Hello, main Mayabol rahi hoon, Apex Finances se. Kya main Mr. Sharma se baat kar sakti hoon? Customer: Haan, main bol raha hoon. Kya hua? ...",
    "Agent: Namaste. Main Priyanka, City Bank credit card department se. Aapka minimum due ₹8,500 hai, jo 10th ko due ho raha hai. Customer: Ji, pata hai. ...",
    "Agent: Hello Mr. Verma, main Aman bol raha hoon. Aapka personal loan EMI 7 days se overdue hai. Customer: Dekhiye, thoda emergency aa gaya tha. ...",
    "Agent: Good afternoon, Ms. Jain. Aapke credit card ka minimum due 15 din se pending hai. Customer: Oh, I forgot completely. ...",
    "Agent: Mr. Khan, aapka loan account N-P-A hone ke risk par hai. 25 days ho gaye hain. Customer: Thik hai, thik hai. ...",
    "Agent: Mr. Reddy, main Legal Department se baat kar raha hoon. Aapka loan 60 days se default mein hai. Customer: Please, visit mat bhejo. ...",
    "Agent: Ma'am, aapka account write-off hone ki verge par hai. 90 days ho gaye hain. Customer: Main itna paisa nahi de sakti. ...",
    "Agent: Mr. Singh, aapka case external agency ko assign ho chuka hai. Hum final discussion ke liye call kar rahe hain. Customer: No, no, personal loan par koi charge nahi hai. ...",
    "Agent: Hello, Mr. Kumar. 60 days outstanding. What is the payment plan? Customer: Maine aapko pehle hi bataya tha, ek transaction fraud tha. ...",
    "Agent: Ms. Pooja, hum aapko 75 days se call kar rahe hain. Aap cooperate nahi kar rahe. Customer: Meri mother hospital mein hain. Serious financial hardship hai. ..."
]

# Loop through each transcript and send POST request
for i, transcript in enumerate(transcripts, start=1):
    payload = {"transcript": transcript}
    response = requests.post(URL, json=payload)
    
    if response.status_code == 200:
        data = response.json()
        print(f"\nTranscript {i} results:")
        print(json.dumps(data, indent=2))
    else:
        print(f"\nTranscript {i} failed with status {response.status_code}: {response.text}")
