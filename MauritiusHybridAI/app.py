"""
Mauritius Hybrid AI - Main Application (Fixed)
Advanced Question Generation System for History & Geography
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import os
import json
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'mauritius_hybrid_ai_secret_key_2024'

# Import RAG modules
from rag.enhanced_retriever import EnhancedRetriever
from rag.llm_generator import LLMBasedGenerator, QuestionType, CognitiveLevel
from rag.enhanced_marker import AnswerMarker
from rag.image_pairer import ImagePairer

# Global instances
_retriever = None
_generator = None
_marker = None
_image_pairer = None


def get_retriever():
    global _retriever
    if _retriever is None:
        try:
            _retriever = EnhancedRetriever()
        except Exception as e:
            print(f"Warning: Could not load retriever: {e}")
            _retriever = None
    return _retriever


def get_generator():
    global _generator
    if _generator is None:
        retriever = get_retriever()
        if retriever:
            _generator = LLMBasedGenerator(retriever)
        else:
            _generator = None
    return _generator


def get_marker():
    global _marker
    if _marker is None:
        _marker = AnswerMarker()
    return _marker


def get_image_pairer():
    global _image_pairer
    if _image_pairer is None:
        try:
            _image_pairer = ImagePairer()
        except Exception as e:
            print(f"Warning: Could not load image pairer: {e}")
            _image_pairer = None
    return _image_pairer


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    try:
        data = request.form
        topic = data.get("topic", "").strip()
        
        # If topic is empty, try custom topic input
        if not topic:
            topic = data.get("topic_custom", "").strip()
        
        # Get question types
        qtype = data.get("qtype", "MCQ")
        qtypes = request.form.getlist("qtypes")
        if qtypes:
            qtype = qtypes[0] if qtypes else qtype
        
        # Get difficulty
        difficulty = data.get("difficulty", "Easy")
        
        # Get number of questions
        num_questions = int(data.get("num_questions", 5))
        include_images = data.get("include_images", "yes") == "yes"
        
        if not topic:
            return render_template("index.html", error="Please select or enter a topic")
        
        # Use simple generator for instant fast question generation
        questions = generate_simple_questions(topic, qtype, num_questions)
        
        # Add images to image-based questions
        if include_images:
            # Get available images from static folder
            images_dir = "MauritiusHybridAI/static/images"
            available_images = []
            if os.path.exists(images_dir):
                available_images = [f for f in os.listdir(images_dir) if f.endswith(('.jpg', '.jpeg', '.png'))]
            
            import random
            image_idx = 0
            
            # Assign images to Image-based Labeling and Image-Essential questions
            for q in questions:
                qtype_str = q.get("type", "")
                if qtype_str in ["Image-based Labeling", "Image-Essential"] and available_images:
                    # Get an image for this question (cycle through available images)
                    img_file = available_images[image_idx % len(available_images)]
                    q["image_filename"] = img_file
                    q["paired_image"] = {"filename": img_file}
                    image_idx += 1
            
            # Also try image pairer for additional images
            pairer = get_image_pairer()
            if pairer:
                for q in questions:
                    qtype_str = q.get("type", "")
                    if qtype_str in ["Image-Essential", "Visual Reasoning"]:
                        pair_result = pairer.pair_with_question(
                            q.get("question_text", ""),
                            topic,
                            qtype_str
                        )
                        if pair_result.get("has_image"):
                            q["paired_image"] = pair_result.get("primary_image", {})
        
        session["quiz"] = {
            "topic": topic,
            "questions": questions,
            "timestamp": datetime.now().isoformat()
        }
        
        return render_template("quiz.html", 
                             topic=topic, 
                             questions=questions,
                             num_questions=len(questions))
    
    except Exception as e:
        print(f"Error generating quiz: {e}")
        return render_template("index.html", error=str(e))


@app.route("/submit_quiz", methods=["POST"])
def submit_quiz():
    try:
        data = request.form
        quiz = session.get("quiz", {})
        questions = quiz.get("questions", [])
        
        if not questions:
            return redirect(url_for("home"))
        
        answers = []
        for i, q in enumerate(questions):
            qid = f"q{i}"
            qtype_str = q.get("type", "")
            
            if qtype_str == "MCQ":
                answer = data.get(f"{qid}_option", "")
            elif qtype_str == "True/False":
                answer = data.get(f"{qid}_tf", "")
            elif qtype_str in ["Fill in the Blank", "Fill"]:
                answer = data.get(f"{qid}_fill", "")
            elif qtype_str == "Matching":
                answer = {}
                for j in range(min(4, len(q.get("matching_pairs", [])))):
                    answer[f"item_{j}"] = data.get(f"{qid}_match_{j}", "")
            elif qtype_str == "Ordering":
                answer = [data.get(f"{qid}_order_{j}", "") for j in range(len(q.get("order_items", [])))]
            else:
                answer = data.get(f"{qid}_text", "")
            
            answers.append(answer)
        
        marker = get_marker()
        
        if marker and questions:
            results = marker.mark_quiz(questions, answers)
        else:
            results = simple_mark_quiz(questions, answers)
        
        session["results"] = results
        
        return render_template("results.html",
                             results=results,
                             topic=quiz.get("topic", ""),
                             questions=questions)
    
    except Exception as e:
        print(f"Error submitting quiz: {e}")
        return redirect(url_for("home"))


@app.route("/api/generate", methods=["POST"])
def api_generate():
    try:
        data = request.json
        topic = data.get("topic", "").strip()
        qtype = data.get("qtype", "MCQ")
        num_questions = int(data.get("num_questions", 5))
        
        if not topic:
            return jsonify({"error": "Topic is required"}), 400
        
        generator = get_generator()
        
        if not generator:
            questions = generate_simple_questions(topic, qtype, num_questions)
        else:
            quiz = generator.generate_quiz(topic, num_questions)
            questions = quiz.get("questions", [])
        
        if not questions:
            questions = generate_simple_questions(topic, qtype, num_questions)
        
        return jsonify({
            "topic": topic,
            "questions": questions,
            "num_questions": len(questions)
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/mark", methods=["POST"])
def api_mark():
    try:
        data = request.json
        questions = data.get("questions", [])
        answers = data.get("answers", [])
        
        if not questions or not answers:
            return jsonify({"error": "Questions and answers required"}), 400
        
        marker = get_marker()
        
        if marker:
            results = marker.mark_quiz(questions, answers)
        else:
            results = simple_mark_quiz(questions, answers)
        
        return jsonify(results)
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/topics")
def topics():
    # Comprehensive topics list matching the question database
    mauritius_topics = [
        # Grade 4 Topics
        "Our Island Mauritius", "Location and Position", "The People of Mauritius",
        "Our National Symbols", "Weather and Climate", "Mountains and Hills",
        "Rivers and Lakes", "Coastal Features",
        
        # Grade 5 Topics
        "History of Mauritius - Dutch Period", "History of Mauritius - French Period",
        "History of Mauritius - British Period", "Mauritius Independence",
        "Sugar Cane Industry", "Tea Industry", "Fishing Industry", "Tourism Industry",
        "Agriculture Other Crops",
        
        # Grade 6 Topics
        "Our Neighbours", "Transport in Mauritius", "Communication",
        "Trade and Industry", "Natural Resources", "Environmental Protection",
        "The Dodo", "Famous Places", "National Festivals", "Traditional Food",
        "Marine Life", "Le Morne Historical Site", "Valuable Plants", "Savanne",
        
        # Additional Common Topics
        "Port Louis", "Flag of Mauritius", "Map of Mauritius", "Climate and Weather",
        "Colonial Period", "Dodo Bird"
    ]
    return render_template("topics.html", topics=mauritius_topics)


def generate_simple_questions(topic, qtype, num_questions):
    import random
    questions = []
    
    # Comprehensive Mauritius History & Geography Questions (Grade 4-6)
    # All questions are curriculum-aligned based on actual textbook content
    mauritius_facts_db = {
        # ==================== GRADE 4 TOPICS ====================
        
        "Our Island Mauritius": [
            {"question": "Mauritius is located in which ocean?", "correct": "Indian Ocean", "options": ["Indian Ocean", "Pacific Ocean", "Atlantic Ocean", "Arctic Ocean"]},
            {"question": "Mauritius is an island in the Indian Ocean. Which continent is nearby?", "correct": "Africa", "options": ["Africa", "Asia", "Europe", "Australia"]},
            {"question": "What is the shape of Mauritius?", "correct": "Roughly oval/egg-shaped", "options": ["Roughly oval/egg-shaped", "Square", "Triangle", "Long and narrow"]},
            {"question": "What is the total area of Mauritius?", "correct": "2,040 square kilometres", "options": ["2,040 square kilometres", "1,000 square kilometres", "5,000 square kilometres", "3,500 square kilometres"]},
            {"question": "Which island is found to the west of Mauritius?", "correct": "Reunion Island", "options": ["Reunion Island", "Rodrigues", "Madagascar", "Seychelles"]},
            {"question": "Which island is found to the east of Mauritius?", "correct": "Rodrigues", "options": ["Rodrigues", "Reunion", "Madagascar", "Fiji"]},
            {"question": "Mauritius lies to the east of which continent?", "correct": "Africa", "options": ["Africa", "Asia", "Europe", "Australia"]},
            {"question": "What is the capital city of Mauritius?", "correct": "Port Louis", "options": ["Port Louis", "Beau Bassin-Rose Hill", "Curepipe", "Vacoas-Phoenix"]}
        ],
        
        "Location and Position": [
            {"question": "Mauritius lies between which latitudes?", "correct": "19°S and 21°S", "options": ["19°S and 21°S", "5°S and 10°S", "22°S and 25°S", "0° and 5°S"]},
            {"question": "Mauritius lies between which longitudes?", "correct": "57°E and 58°E", "options": ["57°E and 58°E", "50°E and 55°E", "60°E and 65°E", "45°E and 50°E"]},
            {"question": "What is the distance from Mauritius to the equator?", "correct": "About 2,200 km south", "options": ["About 2,200 km south", "About 500 km north", "About 5,000 km south", "At the equator"]},
            {"question": "Which ocean surrounds Mauritius?", "correct": "Indian Ocean", "options": ["Indian Ocean", "Pacific Ocean", "Atlantic Ocean", "Mediterranean Sea"]},
            {"question": "Mauritius is part of which island group?", "correct": "Mascarene Islands", "options": ["Mascarene Islands", "Seychelles", "Comoros", "Madagascar Islands"]}
        ],
        
        "The People of Mauritius": [
            {"question": "Which community is the largest in Mauritius?", "correct": "Hindu", "options": ["Hindu", "Muslim", "Christian", "Chinese"]},
            {"question": "What are the main communities in Mauritius?", "correct": "Hindus, Muslims, Creoles, Chinese", "options": ["Hindus, Muslims, Creoles, Chinese", "Only Hindus and Muslims", "Africans and Europeans", "Only Creoles"]},
            {"question": "What is the main religion in Mauritius?", "correct": "Hinduism", "options": ["Hinduism", "Islam", "Christianity", "Buddhism"]},
            {"question": "What do we call people of mixed African and European descent?", "correct": "Creoles", "options": ["Creoles", "Indo-Mauritians", "Sino-Mauritians", "Franco-Mauritians"]},
            {"question": "What languages are spoken in Mauritius?", "correct": "English, French, Creole, Hindi, Bhojpuri", "options": ["English, French, Creole, Hindi, Bhojpuri", "Only English", "Only French", "English and Creole only"]}
        ],
        
        "Our National Symbols": [
            {"question": "How many stripes are on the Mauritius flag?", "correct": "Four", "options": ["Four", "Three", "Five", "Six"]},
            {"question": "What are the colours of the Mauritius flag?", "correct": "Red, blue, yellow, green", "options": ["Red, blue, yellow, green", "Red, white, blue, black", "Green, white, red, orange", "Blue, yellow, white, red"]},
            {"question": "What does the red stripe on the flag represent?", "correct": "The struggle for freedom", "options": ["The struggle for freedom", "The sea", "The wealth", "The sky"]},
            {"question": "What does the blue stripe represent?", "correct": "The Indian Ocean", "options": ["The Indian Ocean", "The sky", "The lakes", "The rivers"]},
            {"question": "What does the yellow stripe represent?", "correct": "The new dawn of liberty", "options": ["The new dawn of liberty", "The sun", "Gold", "Sand"]},
            {"question": "What does the green stripe represent?", "correct": "The land and agriculture", "options": ["The land and agriculture", "Forests", "Mountains", "Fields"]},
            {"question": "What is the name of our national anthem?", "correct": "Glory to Thee, Mauritius", "options": ["Glory to Thee, Mauritius", "Motherland", "Mauritius Our Home", "Land of Freedom"]},
            {"question": "Who wrote the national anthem?", "correct": "Jean Georges Prosper", "options": ["Jean Georges Prosper", "Sir Seewoosagur Ramgoolam", "Maurice Vir", "Leck"]},
            {"question": "What does the national emblem show?", "correct": "A palm tree, dodo, and keys", "options": ["A palm tree, dodo, and keys", "A lion and crown", "A ship and waves", "A mountain and star"]},
            {"question": "When do we celebrate our National Day?", "correct": "12th March", "options": ["12th March", "1st July", "15th August", "2nd November"]}
        ],
        
        "Weather and Climate": [
            {"question": "What type of climate does Mauritius have?", "correct": "Tropical maritime climate", "options": ["Tropical maritime climate", "Desert climate", "Temperate climate", "Arctic climate"]},
            {"question": "When is the summer season in Mauritius?", "correct": "November to April", "options": ["November to April", "May to October", "January to June", "July to December"]},
            {"question": "When is the winter season in Mauritius?", "correct": "May to October", "options": ["May to October", "November to April", "January to March", "September to December"]},
            {"question": "What is the average temperature in summer?", "correct": "27°C to 30°C", "options": ["27°C to 30°C", "20°C to 23°C", "35°C to 38°C", "15°C to 18°C"]},
            {"question": "What is the average temperature in winter?", "correct": "18°C to 24°C", "options": ["18°C to 24°C", "10°C to 15°C", "25°C to 30°C", "5°C to 10°C"]},
            {"question": "What causes rainfall in Mauritius?", "correct": "Southeast trade winds and monsoons", "options": ["Southeast trade winds and monsoons", "Volcanic activity", "Ocean currents only", "Forest fires"]},
            {"question": "Which coast receives more rainfall?", "correct": "Windward coast (east and southeast)", "options": ["Windward coast (east and southeast)", "Leeward coast (west)", "All coasts equally", "Only the north"]},
            {"question": "What is a cyclone?", "correct": "A violent tropical storm with strong winds", "options": ["A violent tropical storm with strong winds", "A type of rain", "A sunny day", "A small breeze"]},
            {"question": "When do cyclones usually occur?", "correct": "Between November and April", "options": ["Between November and April", "Between May and October", "Throughout the year", "Only in December"]},
            {"question": "What is the name of the climate zone near the coast?", "correct": "Coastal plain", "options": ["Coastal plain", "Highland zone", "Forest zone", "Desert zone"]}
        ],
        
        "Mountains and Hills": [
            {"question": "What is the highest mountain in Mauritius?", "correct": "Piton de la Petite Riviere Noire", "options": ["Piton de la Petite Riviere Noire", "Le Morne Brabant", "Piton de la Grande Montagne", "Montagne du Rempart"]},
            {"question": "How high is the highest mountain in Mauritius?", "correct": "828 metres", "options": ["828 metres", "556 metres", "1,000 metres", "400 metres"]},
            {"question": "Where is Le Morne Brabant located?", "correct": "Southwest coast", "options": ["Southwest coast", "North coast", "East coast", "West coast"]},
            {"question": "Le Morne Brabant is how many metres high?", "correct": "556 metres", "options": ["556 metres", "828 metres", "300 metres", "600 metres"]},
            {"question": "What is a plateau?", "correct": "A flat area of high land", "options": ["A flat area of high land", "A deep valley", "A mountain peak", "A beach"]},
            {"question": "What is the name of the plateau in central Mauritius?", "correct": "Moka Plateau", "options": ["Moka Plateau", "Plateau Central", "Bambou Plateau", "Candos Plateau"]},
            {"question": "What are the three mountain ranges in Mauritius?", "correct": "Moka, Black River, Grand Port", "options": ["Moka, Black River, Grand Port", "North, South, East", "West, Central, East", "Coastal, Mountain, Valley"]}
        ],
        
        "Rivers and Lakes": [
            {"question": "What is the longest river in Mauritius?", "correct": "Riviere du Rempart", "options": ["Riviere du Rempart", "Riviere Noire", "Riviere des Galets", "Riviere du Sud Est"]},
            {"question": "Where do most rivers in Mauritius start?", "correct": "From the central plateau", "options": ["From the central plateau", "From the coast", "From Le Morne", "From the sea"]},
            {"question": "What is a dam used for?", "correct": "To store water for use", "options": ["To store water for use", "To create electricity only", "For fishing", "As a boundary"]},
            {"question": "What is the main source of water in Mauritius?", "correct": "Rivers and reservoirs", "options": ["Rivers and reservoirs", "Groundwater only", "Desalination", "Rainwater only"]},
            {"question": "What is an estuary?", "correct": "Where a river meets the sea", "options": ["Where a river meets the sea", "A mountain peak", "A lake", "A forest"]}
        ],
        
        "Coastal Features": [
            {"question": "What is a lagoon?", "correct": "Shallow water between the reef and shore", "options": ["Shallow water between the reef and shore", "Deep ocean water", "A river mouth", "A mountain lake"]},
            {"question": "What is a coral reef?", "correct": "Underwater structure made by tiny sea animals", "options": ["Underwater structure made by tiny sea animals", "A type of fish", "A beach", "A boat"]},
            {"question": "What is a beach made of?", "correct": "Sand", "options": ["Sand", "Rocks only", "Mud", "Concrete"]},
            {"question": "What protects the coast from waves?", "correct": "Coral reefs", "options": ["Coral reefs", "Mountains", "Buildings", "Forests"]},
            {"question": "What is a peninsula?", "correct": "Land that sticks out into the sea", "options": ["Land that sticks out into the sea", "A type of island", "A mountain", "A river"]}
        ],
        
        # ==================== GRADE 5 TOPICS ====================
        
        "History of Mauritius - Dutch Period": [
            {"question": "When did the Dutch colonise Mauritius?", "correct": "1638 to 1710", "options": ["1638 to 1710", "1500 to 1600", "1715 to 1810", "1810 to 1968"]},
            {"question": "What was Mauritius called under Dutch rule?", "correct": "Mauritius", "options": ["Mauritius", "Ile de France", "Ile Maurice", "Cabo Verde"]},
            {"question": "Why did the Dutch come to Mauritius?", "correct": "To use it as a stopover for ships", "options": ["To use it as a stopover for ships", "To find gold", "For tourism", "To start schools"]},
            {"question": "What did the Dutch introduce to Mauritius?", "correct": "Sugar cane, deer, and ebony trees", "options": ["Sugar cane, deer, and ebony trees", "Tea, rice, spices", "Coffee and cotton", "Nothing"]},
            {"question": "Why did the Dutch leave Mauritius?", "correct": "Due to cyclones and difficult conditions", "options": ["Due to cyclones and difficult conditions", "Because they found gold", "They were invited to leave", "Due to lack of tourists"]},
            {"question": "Who was the Dutch governor of Mauritius?", "correct": "Adriaan van der Stel", "options": ["Adriaan van der Stel", "Mahé de Labourdonnais", "Pierre Poivre", "Isabelle"]},
            {"question": "What is the Dutch legacy in Mauritius?", "correct": "Place names like 'Stad' and 'Bokel'", "options": ["Place names like 'Stad' and 'Bokel'", "Language only", "Food only", "Nothing"]}
        ],
        
        "History of Mauritius - French Period": [
            {"question": "When did the French rule Mauritius?", "correct": "1715 to 1810", "options": ["1715 to 1810", "1638 to 1710", "1810 to 1968", "1900 to 1950"]},
            {"question": "What was Mauritius called under French rule?", "correct": "Ile de France", "options": ["Ile de France", "Mauritius", "Nouvelle Ile", "La Grande Ile"]},
            {"question": "Who was the famous French governor?", "correct": "Mahé de Labourdonnais", "options": ["Mahé de Labourdonnais", "Napoleon Bonaparte", "Louis XV", "Pierre Poivre"]},
            {"question": "What was the main economic activity under French rule?", "correct": "Sugar production", "options": ["Sugar production", "Tea growing", "Fishing", "Mining"]},
            {"question": "What language did the French colonists speak?", "correct": "French", "options": ["French", "English", "Dutch", "Portuguese"]},
            {"question": "What forts were built by the French?", "correct": "Fort Dauphin, Fort Royal, Fort Moka", "options": ["Fort Dauphin, Fort Royal, Fort Moka", "Fort Adelaide only", "No forts", "Modern forts"]},
            {"question": "What happened to the French settlers after British takeover?", "correct": "They were allowed to keep their property", "options": ["They were allowed to keep their property", "They were forced to leave", "They were sent to prison", "Nothing"]}
        ],
        
        "History of Mauritius - British Period": [
            {"question": "When did the British take control of Mauritius?", "correct": "1810", "options": ["1810", "1800", "1820", "1790"]},
            {"question": "What name did the British give to Mauritius?", "correct": "Mauritius", "options": ["Mauritius", "Ile de France", "British Mauritius", "New Mauritius"]},
            {"question": "What was the main export under British rule?", "correct": "Sugar", "options": ["Sugar", "Tea", "Coffee", "Tobacco"]},
            {"question": "What did the British bring to Mauritius?", "correct": "Indian indentured labourers", "options": ["Indian indentured labourers", "Chinese settlers", "British families", "African slaves"]},
            {"question": "When did indentured labour start?", "correct": "1829", "options": ["1829", "1810", "1850", "1900"]},
            {"question": "How long did indentured labourers work?", "correct": "5 years", "options": ["5 years", "10 years", "1 year", "For life"]},
            {"question": "What was the population of Mauritius in 1835?", "correct": "About 70,000", "options": ["About 70,000", "About 10,000", "About 200,000", "About 500,000"]},
            {"question": "What happened in 1835?", "correct": "Slavery was abolished", "options": ["Slavery was abolished", "Independence was granted", "The British left", "A new constitution was signed"]}
        ],
        
        "Mauritius Independence": [
            {"question": "When did Mauritius gain independence?", "correct": "12th March 1968", "options": ["12th March 1968", "1st July 1968", "15th August 1967", "12th March 1960"]},
            {"question": "Who was the first Prime Minister of Mauritius?", "correct": "Sir Seewoosagur Ramgoolam", "options": ["Sir Seewoosagur Ramgoolam", "Sir Anerood Jugnauth", "Paul Berenger", "Navin Ramgoolam"]},
            {"question": "From which country did Mauritius gain independence?", "correct": "Britain", "options": ["Britain", "France", "Netherlands", "Portugal"]},
            {"question": "Which party led Mauritius to independence?", "correct": "Labour Party", "options": ["Labour Party", "Muvement Militant Mauricien", "PMSD", "IFB"]},
            {"question": "When did Mauritius become a republic?", "correct": "12th March 1992", "options": ["12th March 1992", "12th March 1968", "1st July 1992", "12th March 1980"]},
            {"question": "Who was the first President of the Republic?", "correct": "Sir Veerasamy Ringadoo", "options": ["Sir Veerasamy Ringadoo", "Sir Seewoosagur Ramgoolam", "Sir Anerood Jugnauth", "Paul Berenger"]},
            {"question": "What is the national day of Mauritius?", "correct": "Independence Day - 12th March", "options": ["Independence Day - 12th March", "Republic Day - 12th March", "National Day - 1st July", "Freedom Day - 1st January"]}
        ],
        
        "Sugar Cane Industry": [
            {"question": "What is the main crop grown in Mauritius?", "correct": "Sugar cane", "options": ["Sugar cane", "Tea", "Tobacco", "Rice"]},
            {"question": "What percentage of agricultural land is used for sugar cane?", "correct": "About 85%", "options": ["About 85%", "About 30%", "About 50%", "About 10%"]},
            {"question": "What type of soil is best for sugar cane?", "correct": "Deep, fertile soil", "options": ["Deep, fertile soil", "Sandy soil", "Rocky soil", "Clay soil"]},
            {"question": "When is sugar cane harvested?", "correct": "June to December", "options": ["June to December", "January to May", "All year round", "September to March"]},
            {"question": "What is sugar cane used for?", "correct": "Sugar, rum, and molasses", "options": ["Sugar, rum, and molasses", "Only sugar", "Tea and coffee", "Building materials"]},
            {"question": "Where is sugar cane mainly grown?", "correct": "Plains and lowlands", "options": ["Plains and lowlands", "Mountains", "Coastal areas", "Forests"]},
            {"question": "What colour are sugar cane plants?", "correct": "Green", "options": ["Green", "Yellow", "Brown", "Red"]},
            {"question": "What is the by-product of sugar used for animal feed?", "correct": "Bagasse", "options": ["Bagasse", "Molasses", "Filter mud", "Cane tops"]},
            {"question": "Where is sugar exported mainly?", "correct": "European Union", "options": ["European Union", "Africa", "Asia", "America"]},
            {"question": "What problem does the sugar industry face?", "correct": "Competition from other sugars", "options": ["Competition from other sugars", "Lack of water", "Pests", "Poor soil"]}
        ],
        
        "Tea Industry": [
            {"question": "Where is tea mainly grown in Mauritius?", "correct": "Bois Cheri and St. Benoit", "options": ["Bois Cheri and St. Benoit", "Port Louis", "Flacq", "Rodrigues"]},
            {"question": "When was tea introduced to Mauritius?", "correct": "1890s", "options": ["1890s", "1700s", "1800s", "1960s"]},
            {"question": "What type of tea is grown in Mauritius?", "correct": "Black tea", "options": ["Black tea", "Green tea", "White tea", "Oolong tea"]},
            {"question": "At what altitude is tea grown?", "correct": "400-600 metres above sea level", "options": ["400-600 metres above sea level", "Sea level", "Above 1000 metres", "Below 100 metres"]},
            {"question": "What is the tea growing region called?", "correct": "The Central Plateau", "options": ["The Central Plateau", "The North", "The South", "The Coast"]},
            {"question": "What is picked from tea plants?", "correct": "Young leaves and buds", "options": ["Young leaves and buds", "Roots", "Flowers", "Stems"]},
            {"question": "What happens to tea leaves after picking?", "correct": "They are dried and processed", "options": ["They are dried and processed", "They are eaten", "They are thrown away", "They are replanted"]},
            {"question": "What other product is made at Bois Cheri?", "correct": "Rum", "options": ["Rum", "Wine", "Beer", "Whisky"]}
        ],
        
        "Fishing Industry": [
            {"question": "What is an important seafood industry in Mauritius?", "correct": "Fishing", "options": ["Fishing", "Fish farming only", "Whaling", "Pearl diving"]},
            {"question": "What type of fish is mainly caught?", "correct": "Tuna", "options": ["Tuna", "Salmon", "Cod", "Sardines"]},
            {"question": "What fishing method is used in Mauritius?", "correct": "Pole and line fishing", "options": ["Pole and line fishing", "Trawling", "Net fishing", "Fish farming"]},
            {"question": "Why is pole and line fishing good?", "correct": "It catches only tuna and is sustainable", "options": ["It catches only tuna and is sustainable", "It is the fastest", "It is the cheapest", "It requires no skill"]},
            {"question": "What is fish vindaye?", "correct": "A traditional Mauritian fish dish", "options": ["A traditional Mauritian fish dish", "A type of fish", "A fishing method", "A place"]},
            {"question": "Where do most fishermen work from?", "correct": "Coastal villages and harbours", "options": ["Coastal villages and harbours", "Inland lakes", "The mountains", "The forest"]},
            {"question": "What is aquaculture?", "correct": "Farming fish and sea creatures", "options": ["Farming fish and sea creatures", "Deep sea fishing", "Sport fishing", "Fishing with nets"]},
            {"question": "What is the main fishing port?", "correct": "Port Louis Harbour", "options": ["Port Louis Harbour", "Blue Bay", "Trou d'Eau Douce", "Le Morne"]}
        ],
        
        "Tourism Industry": [
            {"question": "What is the main foreign exchange earner?", "correct": "Tourism", "options": ["Tourism", "Sugar", "Textiles", "Fishing"]},
            {"question": "Why do tourists come to Mauritius?", "correct": "Beautiful beaches and climate", "options": ["Beautiful beaches and climate", "Mountains only", "Cities", "Shopping"]},
            {"question": "What is a hotel resort?", "correct": "A place where tourists stay", "options": ["A place where tourists stay", "A type of beach", "A restaurant", "A transport service"]},
            {"question": "What is eco-tourism?", "correct": "Tourism that protects the environment", "options": ["Tourism that protects the environment", "Beach tourism only", "City tourism", "Shopping tourism"]},
            {"question": "What tourist activities are popular?", "correct": "Swimming, snorkeling, diving", "options": ["Swimming, snorkeling, diving", "Skiing only", "Mountain climbing", "Desert safaris"]},
            {"question": "How does tourism help Mauritius?", "correct": "Creates jobs and earns money", "options": ["Creates jobs and earns money", "Causes pollution", "Uses water", "Damages beaches"]},
            {"question": "What should tourists respect?", "correct": "Local culture and environment", "options": ["Local culture and environment", "Nothing", "Only the beaches", "Only the hotels"]}
        ],
        
        "Agriculture Other Crops": [
            {"question": "What other crops are grown in Mauritius?", "correct": "Maize, potatoes, tomatoes, onions", "options": ["Maize, potatoes, tomatoes, onions", "Wheat only", "Cotton and jute", "Nothing else"]},
            {"question": "What is market gardening?", "correct": "Growing vegetables for sale", "options": ["Growing vegetables for sale", "Growing flowers only", "Growing fruits", "Growing rice"]},
            {"question": "What fruits are grown?", "correct": "Mangoes, lychees, pineapples, bananas", "options": ["Mangoes, lychees, pineapples, bananas", "Apples and grapes", "Oranges and lemons", "Only bananas"]},
            {"question": "What is flower cultivation?", "correct": "Growing ornamental flowers", "options": ["Growing ornamental flowers", "Growing vegetables", "Growing sugar cane", "Growing rice"]},
            {"question": "Where are vegetables mainly grown?", "correct": "Highlands and river valleys", "options": ["Highlands and river valleys", "Coastal areas", "Forests", "Cities"]}
        ],
        
        # ==================== GRADE 6 TOPICS ====================
        
        "Our Neighbours": [
            {"question": "Which island is to the southwest of Mauritius?", "correct": "Reunion Island", "options": ["Reunion Island", "Rodrigues", "Madagascar", "Seychelles"]},
            {"question": "How far is Reunion from Mauritius?", "correct": "About 230 km", "options": ["About 230 km", "About 50 km", "About 500 km", "About 1000 km"]},
            {"question": "What is special about Reunion?", "correct": "It has an active volcano", "options": ["It has an active volcano", "It is flat", "It has no beaches", "It is part of Africa"]},
            {"question": "What is the capital of Reunion?", "correct": "Saint-Denis", "options": ["Saint-Denis", "Saint-Pierre", "Saint-Louis", "Saint-Benoit"]},
            {"question": "Which island is to the east of Mauritius?", "correct": "Rodrigues", "options": ["Rodrigues", "Reunion", "Madagascar", "Comoros"]},
            {"question": "How far is Rodrigues from Mauritius?", "correct": "About 560 km", "options": ["About 560 km", "About 100 km", "About 1000 km", "About 50 km"]},
            {"question": "What is Rodrigues known for?", "correct": "Cattle, goats, and tourism", "options": ["Cattle, goats, and tourism", "Sugar cane only", "Tea plantations", "Mining"]},
            {"question": "What is the capital of Rodrigues?", "correct": "Port Mathurin", "options": ["Port Mathurin", "Rodrigues City", "East Port", "Victoria"]},
            {"question": "What ocean are these islands in?", "correct": "Indian Ocean", "options": ["Indian Ocean", "Pacific Ocean", "Atlantic Ocean", "Mediterranean Sea"]},
            {"question": "Which country governs these islands?", "correct": "France", "options": ["France", "Britain", "Mauritius", "Independent"]}
        ],
        
        "Transport in Mauritius": [
            {"question": "What is the main means of transport?", "correct": "Roads and buses", "options": ["Roads and buses", "Trains", "Airplanes", "Boats"]},
            {"question": "What side of the road do we drive on?", "correct": "Left", "options": ["Left", "Right", "Both", "Depends"]},
            {"question": "What is the main port?", "correct": "Port Louis Harbour", "options": ["Port Louis Harbour", "Blue Bay", "Trou d'Eau Douce", "Mahbourg"]},
            {"question": "What is the main airport?", "correct": "Sir Seewoosagur Ramgoolam International Airport", "options": ["Sir Seewoosagur Ramgoolam International Airport", "Plaine Corail", "Rodrigues Airport", "Sir GA"]},
            {"question": "Where is the international airport located?", "correct": "Plaine Magnien (Southeast)", "options": ["Plaine Magnien (Southeast)", "Port Louis", "Curepipe", "Rodrigues"]},
            {"question": "What is the government transport service called?", "correct": "National Transport Authority (NTA)", "options": ["National Transport Authority (NTA)", "Bus Corporation", "Transport Ministry", "Road Services"]},
            {"question": "What are the main roads called?", "correct": "Motorway M1 and M2", "options": ["Motorway M1 and M2", "Highway 1 and 2", "Route 1", "Main Road A"]},
            {"question": "How do people travel between islands?", "correct": "By plane and ship", "options": ["By plane and ship", "By swimming", "By tunnel", "By bridge"]}
        ],
        
        "Communication": [
            {"question": "What are the main means of communication?", "correct": "Telephone, internet, post", "options": ["Telephone, internet, post", "Only letters", "Only newspapers", "Only radio"]},
            {"question": "What is a smartphone used for?", "correct": "Calling, texting, internet, apps", "options": ["Calling, texting, internet, apps", "Only calling", "Only games", "Nothing"]},
            {"question": "What is the internet?", "correct": "A worldwide network of computers", "options": ["A worldwide network of computers", "A type of phone", "A television network", "A radio"]},
            {"question": "How can we send letters?", "correct": "Post office and couriers", "options": ["Post office and couriers", "Only by email", "Only by phone", "Nothing"]},
            {"question": "What are social media?", "correct": "Websites to share and communicate", "options": ["Websites to share and communicate", "News papers", "Television", "Radio stations"]},
            {"question": "What is a newspaper?", "correct": "Printed news daily or weekly", "options": ["Printed news daily or weekly", "A book", "A magazine only", "A novel"]},
            {"question": "What is a broadcasting station?", "correct": "Radio and TV programmes", "options": ["Radio and TV programmes", "A post office", "A school", "A hospital"]}
        ],
        
        "Trade and Industry": [
            {"question": "What does Mauritius export?", "correct": "Sugar, textiles, fish, tourism services", "options": ["Sugar, textiles, fish, tourism services", "Only sugar", "Only clothes", "Nothing"]},
            {"question": "What does Mauritius import?", "correct": "Food, machinery, fuel, vehicles", "options": ["Food, machinery, fuel, vehicles", "Nothing", "Only sugar", "Only clothes"]},
            {"question": "What is an export?", "correct": "Selling goods to other countries", "options": ["Selling goods to other countries", "Buying goods", "Keeping goods", "Throwing away goods"]},
            {"question": "What is an import?", "correct": "Buying goods from other countries", "options": ["Buying goods from other countries", "Selling goods", "Making goods", "Growing goods"]},
            {"question": "What is a Freeport?", "correct": "A place for re-exporting goods", "options": ["A place for re-exporting goods", "A beach", "A shopping centre", "A factory"]},
            {"question": "What is the currency of Mauritius?", "correct": "Mauritian Rupee", "options": ["Mauritian Rupee", "Dollar", "Euro", "Pound"]},
            {"question": "What is the symbol for the rupee?", "correct": "Rs", "options": ["Rs", "$", "€", "£"]},
            {"question": "What is an EPZ?", "correct": "Export Processing Zone", "options": ["Export Processing Zone", "Education Zone", "Entertainment Zone", "Energy Zone"]}
        ],
        
        "Natural Resources": [
            {"question": "What are natural resources?", "correct": "Things from nature we can use", "options": ["Things from nature we can use", "Man-made things", "Food only", "Buildings"]},
            {"question": "What are renewable resources?", "correct": "Resources that can be replaced", "options": ["Resources that can be replaced", "Resources that run out", "Rare resources", "Man-made resources"]},
            {"question": "What is a non-renewable resource?", "correct": "Resources that cannot be replaced", "options": ["Resources that cannot be replaced", "Water", "Trees", "Fish"]},
            {"question": "What are examples of renewable resources?", "correct": "Water, sunlight, wind, fish", "options": ["Water, sunlight, wind, fish", "Oil", "Coal", "Gas"]},
            {"question": "What are examples of non-renewable resources?", "correct": "Oil, gas, minerals", "options": ["Oil, gas, minerals", "Water", "Trees", "Fish"]},
            {"question": "What is solar energy?", "correct": "Energy from the sun", "options": ["Energy from the sun", "Energy from coal", "Energy from wind", "Energy from water"]},
            {"question": "How can we save energy?", "correct": "Turn off lights, use less water", "options": ["Turn off lights, use less water", "Use more", "Waste water", "Cut down trees"]}
        ],
        
        "Environmental Protection": [
            {"question": "Why should we protect the environment?", "correct": "To keep our island healthy", "options": ["To keep our island healthy", "For tourists", "For animals only", "Nothing"]},
            {"question": "What is pollution?", "correct": "Harmful substances in air, water, land", "options": ["Harmful substances in air, water, land", "Clean air", "Beautiful scenery", "Good weather"]},
            {"question": "What causes water pollution?", "correct": "Waste from factories and homes", "options": ["Waste from factories and homes", "Rain", "Clean water", "Fish"]},
            {"question": "How can we reduce waste?", "correct": "Recycle, reuse, compost", "options": ["Recycle, reuse, compost", "Throw away", "Burn everything", "Bury it"]},
            {"question": "What is recycling?", "correct": "Turning waste into new products", "options": ["Turning waste into new products", "Throwing away", "Burning", "Burying"]},
            {"question": "What are protected areas?", "correct": "Places where wildlife is safe", "options": ["Places where wildlife is safe", "Cities", "Factories", "Beaches"]},
            {"question": "What is the national park?", "correct": "A protected natural area", "options": ["A protected natural area", "A city", "A shopping centre", "A factory"]},
            {"question": "What can we do to help the environment?", "correct": "Plant trees, clean beaches, save water", "options": ["Plant trees, clean beaches, save water", "Cut trees", "Waste water", "Litter"]}
        ],
        
        "The Dodo": [
            {"question": "What is the Dodo?", "correct": "A flightless bird unique to Mauritius", "options": ["A flightless bird unique to Mauritius", "A type of fish", "A flower", "A tree"]},
            {"question": "Why was the Dodo called 'dodo'?", "correct": "From the Portuguese word 'doudo'", "options": ["From the Portuguese word 'doudo'", "Because it was silly", "Mauritian word", "British name"]},
            {"question": "When did the Dodo become extinct?", "correct": "Late 1600s", "options": ["Late 1600s", "1800s", "1500s", "1900s"]},
            {"question": "Why did the Dodo become extinct?", "correct": "Hunted by humans and animals", "options": ["Hunted by humans and animals", "Climate change", "Disease only", "Lack of food"]},
            {"question": "What was special about the Dodo?", "correct": "It could not fly and was friendly", "options": ["It could not fly and was friendly", "It could swim very fast", "It was very small", "It lived in trees"]},
            {"question": "Where can we see a Dodo skeleton?", "correct": "Natural History Museum in Port Louis", "options": ["Natural History Museum in Port Louis", "Beaches", "Mountains", "Zoo"]},
            {"question": "What does the Dodo symbolise?", "correct": "Extinction and conservation", "options": ["Extinction and conservation", "Freedom", "Wealth", "Power"]}
        ],
        
        "Famous Places": [
            {"question": "What is Chamarel famous for?", "correct": "Seven Coloured Earth", "options": ["Seven Coloured Earth", "Beaches", "Mountains", "Factories"]},
            {"question": "What makes the Seven Coloured Earth special?", "correct": "Different coloured sand dunes", "options": ["Different coloured sand dunes", "Coloured water", "Coloured flowers", "Coloured rocks"]},
            {"question": "What is the Black River Gorges?", "correct": "A national park with waterfalls", "options": ["A national park with waterfalls", "A city", "A beach", "A factory"]},
            {"question": "Where is Blue Bay?", "correct": "Southeast coast", "options": ["Southeast coast", "North coast", "West coast", "South coast"]},
            {"question": "What is special about Blue Bay?", "correct": "Marine park with coral and fish", "options": ["Marine park with coral and fish", "Black sand beach", "Mountain view", "City"]},
            {"question": "What is Ile aux Cerfs?", "correct": "A beautiful island with beach", "options": ["A beautiful island with beach", "A forest", "A mountain", "A lake"]},
            {"question": "What can we do at the Casela Nature Park?", "correct": "See animals and enjoy activities", "options": ["See animals and enjoy activities", "Only shopping", "Only beach", "Nothing"]}
        ],
        
        "National Festivals": [
            {"question": "When is Independence Day celebrated?", "correct": "12th March", "options": ["12th March", "1st July", "15th August", "25th December"]},
            {"question": "When is Thaipoosam Cavadee celebrated?", "correct": "January or February", "options": ["January or February", "May", "August", "December"]},
            {"question": "What is Diwali?", "correct": "Festival of Lights", "options": ["Festival of Lights", "New Year", "Harvest festival", "National day"]},
            {"question": "When is Diwali celebrated?", "correct": "October or November", "options": ["October or November", "January", "May", "December"]},
            {"question": "What is Holi?", "correct": "Festival of Colours", "options": ["Festival of Colours", "Festival of Lights", "National Day", "Harvest festival"]},
            {"question": "When is Eid-ul-Fitr celebrated?", "correct": "After Ramadan", "options": ["After Ramadan", "In January", "In May", "In December"]},
            {"question": "When is Christmas celebrated?", "correct": "25th December", "options": ["25th December", "1st January", "12th March", "15th August"]},
            {"question": "What is the national day of Labour?", "correct": "1st May", "options": ["1st May", "12th March", "1st July", "15th August"]}
        ],
        
        "Traditional Food": [
            {"question": "What is dholl puri?", "correct": "Flatbread made from ground peas", "options": ["Flatbread made from ground peas", "Rice dish", "Noodles", "Salad"]},
            {"question": "What is served with dholl puri?", "correct": "Rougail and bread", "options": ["Rougail and bread", "Only sugar", "Soup", "Curry only"]},
            {"question": "What is rougail?", "correct": "Spicy tomato or fish relish", "options": ["Spicy tomato or fish relish", "Bread", "Rice", "Noodles"]},
            {"question": "What are gateaux piment?", "correct": "Chilli bites", "options": ["Chilli bites", "Sweet cakes", "Bread", "Rice dish"]},
            {"question": "What is gateaux patate?", "correct": "Sweet potato cake", "options": ["Sweet potato cake", "Bread", "Rice", "Salad"]},
            {"question": "What is a typical Creole dish?", "correct": "Octopus curry", "options": ["Octopus curry", "Pizza", "Hamburger", "Sushi"]},
            {"question": "What is palm heart salad?", "correct": "Salad from the heart of a palm tree", "options": ["Salad from the heart of a palm tree", "Green salad", "Fruit salad", "Potato salad"]},
            {"question": "What is the national dish?", "correct": "Dholl puri with rougail", "options": ["Dholl puri with rougail", "Pizza", "Hamburger", "Sushi"]}
        ],
        
        "Marine Life": [
            {"question": "What marine animals can be seen?", "correct": "Dolphins, whales, turtles, fish", "options": ["Dolphins, whales, turtles, fish", "Only fish", "Sharks only", "Whales only"]},
            {"question": "Where can we see dolphins?", "correct": "Tamarin Bay and west coast", "options": ["Tamarin Bay and west coast", "East coast only", "North coast", "Everywhere"]},
            {"question": "What type of whales are seen?", "correct": "Sperm whales and humpback whales", "options": ["Sperm whales and humpback whales", "Blue whales", "Killer whales", "No whales"]},
            {"question": "What is a coral reef?", "correct": "Underwater city of sea creatures", "options": ["Underwater city of sea creatures", "A beach", "A boat", "A rock"]},
            {"question": "What is a lagoon?", "correct": "Shallow, warm water near shore", "options": ["Shallow, warm water near shore", "Deep ocean", "River water", "Lake"]},
            {"question": "What activities can we do in the sea?", "correct": "Swimming, snorkeling, diving", "options": ["Swimming, snorkeling, diving", "Skiing", "Surfing only", "Nothing"]},
            {"question": "What is the national flower?", "correct": "Trochetia", "options": ["Trochetia", "Rose", "Lotus", "Sunflower"]},
            {"question": "Where does Trochetia grow?", "correct": "In the highlands", "options": ["In the highlands", "Beaches", "Deserts", "Cities"]}
        ],
        
        "Le Morne Historical Site": [
            {"question": "What is Le Morne Brabant?", "correct": "A historic peninsula and mountain", "options": ["A historic peninsula and mountain", "A beach resort", "A shopping centre", "A city"]},
            {"question": "Why is Le Morne important?", "correct": "It symbolises slave resistance", "options": ["It symbolises slave resistance", "It is pretty", "It is high", "It has a beach"]},
            {"question": "When were slaves freed?", "correct": "1835", "options": ["1835", "1800", "1900", "1968"]},
            {"question": "When was Le Morne declared a UNESCO site?", "correct": "2008", "options": ["2008", "1998", "2015", "2000"]},
            {"question": "What happened at Le Morne in 1835?", "correct": "Slaves were declared free", "options": ["Slaves were declared free", "A battle", "A treaty signed", "A new settlement"]},
            {"question": "What do we call those who escaped slavery?", "correct": "Marrons or runaway slaves", "options": ["Marrons or runaway slaves", "Farmers", "Workers", "Settlers"]},
            {"question": "How tall is Le Morne Brabant?", "correct": "556 metres", "options": ["556 metres", "100 metres", "828 metres", "1000 metres"]},
            {"question": "What can visitors do at Le Morne?", "correct": "Hiking and sightseeing", "options": ["Hiking and sightseeing", "Swimming", "Skiing", "Shopping"]}
        ],
        
        "Valuable Plants": [
            {"question": "What is the national tree?", "correct": "Banyan tree", "options": ["Banyan tree", "Palm tree", "Mango tree", "Pine tree"]},
            {"question": "What is ebony?", "correct": "A valuable dark wood", "options": ["A valuable dark wood", "A flower", "A fruit", "A grass"]},
            {"question": "What was the Dutch name for Mauritius?", "correct": "Mauritius", "options": ["Mauritius", "Ile de France", "Cabo Verde", "Stad"]},
            {"question": "What is a native plant?", "correct": "A plant that grows naturally here", "options": ["A plant that grows naturally here", "An imported plant", "A garden plant", "A farm crop"]},
            {"question": "What is a protected plant?", "correct": "A plant that cannot be taken", "options": ["A plant that cannot be taken", "A common plant", "A farm crop", "A garden flower"]},
            {"question": "What is deforestation?", "correct": "Cutting down trees", "options": ["Cutting down trees", "Planting trees", "Watering plants", "Harvesting crops"]},
            {"question": "Why should we plant trees?", "correct": "For oxygen, shade, and soil", "options": ["For oxygen, shade, and soil", "For cutting", "For nothing", "For exports"]}
        ],
        
        "Savanne": [
            {"question": "What is the Savanne district?", "correct": "Southern district of Mauritius", "options": ["Southern district of Mauritius", "Northern district", "Capital city", "An island"]},
            {"question": "What is the main town in Savanne?", "correct": "Souillac", "options": ["Souillac", "Port Louis", "Curepipe", "Mahbourg"]},
            {"question": "What is Rochester Falls known for?", "correct": "Beautiful waterfalls", "options": ["Beautiful waterfalls", "Beaches", "Mountains", "Markets"]},
            {"question": "What is the distance to the south from Port Louis?", "correct": "About 45 km", "options": ["About 45 km", "About 5 km", "About 200 km", "About 500 km"]},
            {"question": "What crops are grown in Savanne?", "correct": "Sugar cane and vegetables", "options": ["Sugar cane and vegetables", "Tea only", "Nothing", "Only forests"]}
        ],
        
        # ==================== ADDITIONAL COMMON TOPICS ====================
        
        "Port Louis": [
            {"question": "What is the capital city of Mauritius?", "correct": "Port Louis", "options": ["Port Louis", "Beau Bassin", "Curepipe", "Quatre Bornes"]},
            {"question": "Port Louis is on which coast?", "correct": "Northwest coast", "options": ["Northwest coast", "Northeast coast", "South coast", "East coast"]},
            {"question": "What is the main port called?", "correct": "Port Louis Harbour", "options": ["Port Louis Harbour", "Blue Bay Marina", "Trou d'Eau Douce", "Mahbourg Harbour"]},
            {"question": "Which famous market is in Port Louis?", "correct": "Port Louis Market", "options": ["Port Louis Market", "Central Market", "Victoria Market", "Curepipe Market"]},
            {"question": "What is a famous landmark in Port Louis?", "correct": "Fort Adelaide", "options": ["Fort Adelaide", "Le Morne", "Seven Coloured Earth", "Bois Cheri"]},
            {"question": "Where is the Natural History Museum located?", "correct": "Port Louis", "options": ["Port Louis", "Curepipe", "Beau Bassin", "Moka"]}
        ],
        
        "Flag of Mauritius": [
            {"question": "How many stripes are on the flag?", "correct": "Four", "options": ["Four", "Three", "Five", "Two"]},
            {"question": "What colors are on the Mauritius flag?", "correct": "Red, Blue, Yellow, Green", "options": ["Red, Blue, Yellow, Green", "Red, White, Blue, Black", "Green, White, Red, Blue", "Yellow, Orange, White, Blue"]},
            {"question": "What does the red stripe represent?", "correct": "Struggle for freedom", "options": ["Struggle for freedom", "Peace", "Wealth", "Agriculture"]},
            {"question": "What does the blue stripe represent?", "correct": "Indian Ocean", "options": ["Indian Ocean", "Sky", "Lakes", "Mountains"]},
            {"question": "What does the yellow represent?", "correct": "New dawn of liberty", "options": ["New dawn of liberty", "Gold", "Sun", "Sand"]},
            {"question": "What does the green represent?", "correct": "Land and agriculture", "options": ["Land and agriculture", "Sea", "Sky", "Buildings"]}
        ],
        
        "Map of Mauritius": [
            {"question": "Mauritius is located in which ocean?", "correct": "Indian Ocean", "options": ["Indian Ocean", "Pacific Ocean", "Atlantic Ocean", "Arctic Ocean"]},
            {"question": "What is the shape of Mauritius?", "correct": "Roughly oval", "options": ["Roughly oval", "Square", "Triangle", "Rectangle"]},
            {"question": "Which island is near Mauritius?", "correct": "Reunion", "options": ["Reunion", "Madagascar", "Seychelles", "Sri Lanka"]},
            {"question": "What is the total area of Mauritius?", "correct": "2,040 sq km", "options": ["2,040 sq km", "1,000 sq km", "5,000 sq km", "3,000 sq km"]},
            {"question": "Mauritius is located east of which continent?", "correct": "Africa", "options": ["Africa", "Asia", "Europe", "Australia"]}
        ],
        
        "Climate and Weather": [
            {"question": "What type of climate does Mauritius have?", "correct": "Tropical", "options": ["Tropical", "Arctic", "Desert", "Temperate"]},
            {"question": "What is the main rainy season?", "correct": "Summer (Nov to Apr)", "options": ["Summer (Nov to Apr)", "Winter (May to Oct)", "Spring", "Autumn"]},
            {"question": "What is the average temperature?", "correct": "25°C", "options": ["25°C", "15°C", "35°C", "10°C"]},
            {"question": "What causes monsoons in Mauritius?", "correct": "Trade winds from Indian Ocean", "options": ["Trade winds from Indian Ocean", "Volcanic activity", "Ocean currents", "Forest fires"]},
            {"question": "What is the weather like in the mountains?", "correct": "Cooler than coast", "options": ["Cooler than coast", "Warmer than coast", "Same as coast", "Always snowy"]}
        ],
        
        "Colonial Period": [
            {"question": "Which European country colonized Mauritius first?", "correct": "Dutch", "options": ["Dutch", "French", "British", "Portuguese"]},
            {"question": "What did the Dutch introduce?", "correct": "Sugar cane and slaves", "options": ["Sugar cane and slaves", "Tea plantations", "Railways", "Schools"]},
            {"question": "Who built Forts in Mauritius?", "correct": "French", "options": ["French", "Dutch", "British", "Portuguese"]},
            {"question": "What language did the French colonists speak?", "correct": "French", "options": ["French", "English", "Dutch", "Portuguese"]},
            {"question": "What was the main economic activity?", "correct": "Sugar production", "options": ["Sugar production", "Mining", "Fishing", "Tourism"]}
        ],
        
        "Dodo Bird": [
            {"question": "Which bird is extinct and found only in Mauritius?", "correct": "Dodo", "options": ["Dodo", "Penguin", "Parrot", "Flamingo"]},
            {"question": "When did the Dodo become extinct?", "correct": "Late 17th century", "options": ["Late 17th century", "Early 18th century", "Late 18th century", "16th century"]},
            {"question": "Why did the Dodo become extinct?", "correct": "Hunted by humans and animals", "options": ["Hunted by humans and animals", "Climate change", "Disease", "Lack of food"]},
            {"question": "What was the Dodo bird known for?", "correct": "Flightless bird", "options": ["Flightless bird", "Fast runner", "Swimming bird", "Flying bird"]},
            {"question": "Where can you see a Dodo skeleton?", "correct": "Natural History Museum", "options": ["Natural History Museum", "Beach", "Mountain", "Market"]}
        ]
    }
    
    # Get facts for topic or create generic ones
    facts_list = mauritius_facts_db.get(topic, [
        {"question": "What is " + topic + "?", "correct": "Important topic", "options": ["Important topic", "Not important", "Unknown", "Different"]},
        {"question": "Where is " + topic + "?", "correct": "Mauritius", "options": ["Mauritius", "Reunion", "Madagascar", "Seychelles"]},
        {"question": "When did " + topic + " happen?", "correct": "19th century", "options": ["19th century", "18th century", "20th century", "17th century"]},
        {"question": "Who was involved in " + topic + "?", "correct": "Local people", "options": ["Local people", "Foreign settlers", "Animals", "Plants"]},
        {"question": "Why is " + topic + " important?", "correct": "Cultural significance", "options": ["Cultural significance", "Economic value", "Political reason", "Religious purpose"]}
    ])
    
    qtypes_map = {
        "MCQ": "MCQ", "True/False": "True/False", "Fill": "Fill in the Blank",
        "Very Short": "Very Short Structured", "Short": "Short Answer",
        "Short Answer": "Short Answer", "Matching": "Matching", "Ordering": "Ordering",
        "Image Labeling": "Image-based Labeling", "Image-Essential": "Image-Essential",
        "Drag Drop": "Drag and Drop Text"
    }
    
    selected_type = qtypes_map.get(qtype, "MCQ")
    
    cognitive_levels = ["Recall", "Comprehension", "Application"]
    
    # Shuffle facts for variety
    available_facts = facts_list.copy()
    random.shuffle(available_facts)
    
    for i in range(num_questions):
        qid = "Q" + str(i+1)
        
        # Get different fact for each question
        fact = available_facts[i % len(available_facts)]
        options = fact["options"].copy()
        random.shuffle(options)
        
        if selected_type == "MCQ":
            # Use the actual question from database
            questions.append({
                "question_id": qid,
                "type": "MCQ",
                "question_text": fact["question"],
                "options": options,
                "correct_answer": fact["correct"],
                "cognitive_level": cognitive_levels[i % len(cognitive_levels)]
            })
        elif selected_type == "True/False":
            # Create True/False based on the actual fact
            is_true = random.choice([True, False])
            if is_true:
                tf_question = fact["question"]
                correct_tf = "True"
            else:
                # Create a false statement by modifying the fact
                tf_question = "The statement '" + fact["question"] + "' is false."
                correct_tf = "False"
            
            questions.append({
                "question_id": qid,
                "type": "True/False",
                "question_text": tf_question,
                "correct_answer": correct_tf,
                "cognitive_level": "Recall"
            })
        elif selected_type == "Fill in the Blank":
            # Create fill in the blank - topic-related questions
            fill_templates = [
                f"In {topic}, ______ is an important feature.",
                f"The main characteristic of {topic} is ______.",
                f"______ is found in {topic}.",
                f"People in {topic} are known for ______.",
                f"During the {topic} period, ______ was important.",
                f"______ is the capital of Mauritius.",
                f"The highest mountain in Mauritius is ______.",
                f"Mauritius gained independence in ______.",
                f"The national flag has ______ stripes.",
                f"______ is the main religion in Mauritius."
            ]
            fill_question = fill_templates[i % len(fill_templates)]
            
            questions.append({
                "question_id": qid,
                "type": "Fill in the Blank",
                "question_text": fill_question,
                "correct_answer": fact["correct"],
                "cognitive_level": "Recall"
            })
        elif selected_type == "Very Short Structured":
            questions.append({
                "question_id": qid,
                "type": "Very Short Structured",
                "question_text": fact["question"],
                "correct_answer": fact["correct"],
                "cognitive_level": "Recall"
            })
        elif selected_type == "Matching":
            questions.append({
                "question_id": qid,
                "type": "Matching",
                "question_text": f"Match the following about {topic}:",
                "options": [fact["correct"]] + [opt for opt in fact["options"] if opt != fact["correct"]][:3],
                "correct_answer": fact["correct"],
                "cognitive_level": "Comprehension"
            })
        elif selected_type == "Ordering":
            # Create ordering questions based on historical events
            order_templates = [
                f"Arrange these events about {topic} in chronological order:",
                f"Put these stages of {topic} in the correct sequence:",
                f"Order these important events related to {topic}:",
                f"Arrange these facts about {topic} from earliest to latest:",
                f"Put these development stages of {topic} in order:"
            ]
            order_options = [
                ["First stage", "Second stage", "Third stage", "Fourth stage"],
                ["Early period", "Middle period", "Later period", "Present day"],
                ["Beginning", "Development", "Growth", "Modern times"],
                ["Early settlers", "Colonial period", "Independence", "Today"],
                ["Step 1", "Step 2", "Step 3", "Step 4"]
            ]
            
            questions.append({
                "question_id": qid,
                "type": "Ordering",
                "question_text": order_templates[i % len(order_templates)],
                "options": order_options[i % len(order_options)],
                "correct_answer": order_options[i % len(order_options)][0],
                "cognitive_level": "Application"
            })
        elif selected_type == "Image-based Labeling":
            # Create image-based questions related to the topic
            img_templates = [
                f"Look at the image and identify what relates to {topic}:",
                f"This picture shows something about {topic}. What is it?",
                f"Based on the image, label the {topic} feature:",
                f"What part of {topic} is shown in this image?",
                f"Identify the main feature of {topic} from the picture:"
            ]
            
            questions.append({
                "question_id": qid,
                "type": "Image-based Labeling",
                "question_text": img_templates[i % len(img_templates)],
                "options": [fact["correct"]] + [opt for opt in fact["options"] if opt != fact["correct"]][:3],
                "correct_answer": fact["correct"],
                "cognitive_level": "Recall",
                "image_required": True
            })
        elif selected_type == "Image-Essential":
            questions.append({
                "question_id": qid,
                "type": "Image-Essential",
                "question_text": fact["question"],
                "options": [fact["correct"], "Something else", "Different thing", "Not this"],
                "correct_answer": fact["correct"],
                "cognitive_level": "Comprehension",
                "image_required": True
            })
        else:
            questions.append({
                "question_id": qid,
                "type": "Short Answer",
                "question_text": fact["question"],
                "correct_answer": fact["correct"],
                "cognitive_level": "Comprehension"
            })
    
    return questions


def simple_mark_quiz(questions, answers):
    total = len(questions) * 10
    earned = 0
    results = []
    
    for i, (q, a) in enumerate(zip(questions, answers)):
        correct = str(q.get("correct_answer", "")).lower().strip()
        answer = str(a).lower().strip()
        
        is_correct = correct == answer or correct in answer or answer in correct
        
        if is_correct:
            earned += 10
        
        results.append({
            "question_num": i + 1,
            "question_text": q.get("question_text", ""),
            "correct_answer": q.get("correct_answer", ""),
            "student_answer": a,
            "is_correct": is_correct,
            "marks": 10 if is_correct else 0
        })
    
    percentage = (earned / total * 100) if total > 0 else 0
    
    return {
        "results": results,
        "total_marks": total,
        "earned_marks": earned,
        "percentage": round(percentage, 1),
        "grade": "Excellent!" if percentage >= 90 else "Good" if percentage >= 70 else "Keep Trying",
        "feedback": "Great job!" if percentage >= 70 else "Keep practicing!"
    }


if __name__ == "__main__":
    models_dir = "MauritiusHybridAI/models"
    text_index = os.path.join(models_dir, "text_index.faiss")
    
    if not os.path.exists(text_index):
        print("\nWarning: Knowledge base not found!")
        print("Run: python MauritiusHybridAI/build_knowledge_base.py")
        print("")
    
    print("\nStarting Mauritius Hybrid AI Quiz Generator...")
    print("Open http://127.0.0.1:5000 in your browser\n")
    app.run(debug=True, port=5000)
