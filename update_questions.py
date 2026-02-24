# Update the Fill in the Blank, Ordering, and Image-based questions to be topic-related

# Read the file
with open('MauritiusHybridAI/app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the Fill in the Blank section
old_fill = '''        elif selected_type == "Fill in the Blank":
            # Create fill in the blank from the fact
            fill_question = fact["question"].replace(fact["correct"], "______")
            # If replacement didn't work, create a proper fill-in-blank
            if "______" not in fill_question:
                fill_question = "The correct answer to: '" + fact["question"] + "' is ______."
            
            questions.append({
                "question_id": qid,
                "type": "Fill in the Blank",
                "question_text": fill_question,
                "correct_answer": fact["correct"],
                "cognitive_level": "Recall"
            })'''

new_fill = '''        elif selected_type == "Fill in the Blank":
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
            })'''

content = content.replace(old_fill, new_fill)

# Replace the Matching section
old_matching = '''        elif selected_type == "Matching":
            questions.append({
                "question_id": qid,
                "type": "Matching",
                "question_text": "Match: " + fact["question"],
                "options": [fact["correct"], "Related fact", "Different topic", "Not related"],
                "correct_answer": fact["correct"],
                "cognitive_level": "Comprehension"
            })'''

new_matching = '''        elif selected_type == "Matching":
            questions.append({
                "question_id": qid,
                "type": "Matching",
                "question_text": f"Match the following about {topic}:",
                "options": [fact["correct"]] + [opt for opt in fact["options"] if opt != fact["correct"]][:3],
                "correct_answer": fact["correct"],
                "cognitive_level": "Comprehension"
            })'''

content = content.replace(old_matching, new_matching)

# Replace the Ordering section
old_ordering = '''        elif selected_type == "Ordering":
            questions.append({
                "question_id": qid,
                "type": "Ordering",
                "question_text": "Arrange: " + fact["question"],
                "options": [fact["correct"], "Related event", "Later event", "Earlier event"],
                "correct_answer": fact["correct"],
                "cognitive_level": "Application"
            })'''

new_ordering = '''        elif selected_type == "Ordering":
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
            })'''

content = content.replace(old_ordering, new_ordering)

# Replace the Image-based Labeling section
old_image = '''        elif selected_type == "Image-based Labeling":
            questions.append({
                "question_id": qid,
                "type": "Image-based Labeling",
                "question_text": fact["question"],
                "options": [fact["correct"], "Feature A", "Feature B", "Feature C"],
                "correct_answer": fact["correct"],
                "cognitive_level": "Recall",
                "image_required": True
            })'''

new_image = '''        elif selected_type == "Image-based Labeling":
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
            })'''

content = content.replace(old_image, new_image)

# Write back
with open('MauritiusHybridAI/app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("All sections updated successfully!")
print("- Fill in the Blank: Updated with topic-related templates")
print("- Matching: Updated with topic-related options")
print("- Ordering: Updated with chronological ordering templates")
print("- Image-based Labeling: Updated with image-related templates")
