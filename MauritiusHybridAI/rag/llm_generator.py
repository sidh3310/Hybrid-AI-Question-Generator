"""
LLM-Based Question Generator with RAG Integration
Generates age-appropriate questions (ages 7-9) using retrieved context.
Supports multiple question types with cognitive variety.
"""

import random
import json
import os
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class QuestionType(Enum):
    """Types of questions to generate."""
    MCQ = "MCQ"
    TRUE_FALSE = "True/False"
    FILL_BLANK = "Fill in the Blank"
    VERY_SHORT = "Very Short Structured"
    SHORT_ANSWER = "Short Answer"
    MATCHING = "Matching"
    ORDERING = "Ordering"
    IMAGE_LABELING = "Image-based Labeling"
    IMAGE_ESSENTIAL = "Image-Essential"  # Requires image to answer
    VISUAL_REASONING = "Visual Reasoning"  # Compare/identify images
    DRAG_DROP_TEXT = "Drag and Drop Text"
    DRAG_DROP_IMAGE = "Drag and Drop Image"


class CognitiveLevel(Enum):
    """Bloom's taxonomy levels for children."""
    RECALL = "Recall"  # Remember facts
    COMPREHENSION = "Comprehension"  # Understand meaning
    APPLICATION = "Application"  # Use knowledge


@dataclass
class GeneratedQuestion:
    """A generated question with metadata."""
    question_id: str
    type: str
    question_text: str
    options: Optional[List[str]] = None
    correct_answer: str = ""
    image_filename: Optional[str] = None
    image_required: bool = False
    cognitive_level: str = "Recall"
    source_text: str = ""
    source_page: int = 0
    source_name: str = ""
    explanation: str = ""


class LLMBasedGenerator:
    """
    LLM-based question generator using RAG.
    Designed for ages 7-9 with simple vocabulary.
    """
    
    # Age-appropriate vocabulary replacements
    SIMPLE_VOCAB = {
        'government': 'leaders', 'population': 'people count',
        'economy': 'money work', 'agriculture': 'farming',
        'manufacturing': 'making things', 'export': 'sell outside',
        'import': 'buy from outside', 'currency': 'money (rupee)',
        'tourism': 'visitors/tourists', 'industry': 'work places',
        'resources': 'things we have', 'environment': 'nature around us',
        'climate': 'weather', 'vegetation': 'plants and trees',
        'colonial': 'old times', 'settlement': 'where people live',
        'independence': 'being free', 'port': 'sea place',
        'harbor': 'boats place', 'capital': 'main city',
        'mountain': 'high land', 'island': 'land in sea',
        'coastal': 'near sea', 'plateau': 'flat high ground',
        'cane': 'sugar cane', 'rupee': 'our money'
    }
    
    # Mauritius-specific topics for grades 4-6
    MAURITIUS_TOPICS = [
        "independence", "sugar cane", "tea", "fishing",
        "Port Louis", "Moka", "Pamplemousses", "capital city",
        "flag", "national anthem", "holidays", "festivals",
        "Le Morne", "Blue Bay", "Ile aux Cerfs", "chamarel",
        "weather", "seasons", "map of mauritius", "neighbors",
        "history of mauritius", "explorers", "dodos",
        "crops", "farming", "markets", "transport"
    ]
    
    def __init__(self, retriever, config: Optional[Dict] = None):
        self.retriever = retriever
        self.config = config or {}
        
        # Generation parameters
        self.max_options = 4
        self.questions_per_topic = 3
        
        # Load simple word list for children
        self._init_vocabulary()
    
    def _init_vocabulary(self):
        """Initialize age-appropriate vocabulary."""
        # Additional simple words for 7-9 year olds
        self.child_words = {
            'explain': 'tell about', 'describe': 'tell about',
            'identify': 'point out', 'compare': 'tell how they are same/different',
            'analyze': 'think about', 'discuss': 'talk about',
            'important': 'special', 'significant': 'special',
            'various': 'many', 'numerous': 'many',
            'primary': 'main', 'secondary': 'other',
            'consequently': 'so', 'therefore': 'so',
            'however': 'but', 'although': 'but'
        }
    
    def simplify_text(self, text: str) -> str:
        """Simplify text for young children."""
        words = text.split()
        simplified = []
        
        for word in words:
            # Check for simple replacements
            lower_word = word.lower().strip('.,!?;:\'\"')
            if lower_word in self.SIMPLE_VOCAB:
                idx = words.index(word)
                words[idx] = self.SIMPLE_VOCAB[lower_word]
        
        return ' '.join(words)
    
    def generate_mcq(self, context: str, topic: str, cognitive: CognitiveLevel) -> GeneratedQuestion:
        """Generate an MCQ question."""
        
        # Create question based on cognitive level
        if cognitive == CognitiveLevel.RECALL:
            templates = [
                "What is the name of the {topic} in Mauritius?",
                "Where is {topic} found in Mauritius?",
                "When did {topic} happen in Mauritius?",
                "Who was involved in {topic} in Mauritius?"
            ]
        elif cognitive == CognitiveLevel.COMPREHENSION:
            templates = [
                "What is {topic}?",
                "Why is {topic} important for Mauritius?",
                "Tell me about {topic} in Mauritius."
            ]
        else:  # APPLICATION
            templates = [
                "How does {topic} help the people of Mauritius?",
                "What would happen if there was no {topic} in Mauritius?",
                "How can we learn more about {topic}?"
            ]
        
        question_text = random.choice(templates).format(topic=topic)
        question_text = self.simplify_text(question_text)
        
        # Generate options (simplified)
        options = [
            "Option A",
            "Option B", 
            "Option C",
            "Option D"
        ]
        
        # Extract key terms from context for more realistic options
        words = context.split()[:10]
        if len(words) > 3:
            options[0] = f"{words[0]} {words[1]} {words[2]}"
        
        return GeneratedQuestion(
            question_id=f"MCQ_{random.randint(1000, 9999)}",
            type=QuestionType.MCQ.value,
            question_text=question_text,
            options=options,
            correct_answer=options[0],
            cognitive_level=cognitive.value,
            source_text=context[:200],
            explanation=f"The answer can be found in the text about {topic}."
        )
    
    def generate_true_false(self, context: str, topic: str, cognitive: CognitiveLevel) -> GeneratedQuestion:
        """Generate a True/False question."""
        
        # Extract a statement from context
        words = context.split()
        if len(words) > 8:
            statement = " ".join(words[:8]) + "."
        else:
            statement = context
        
        statement = self.simplify_text(statement)
        
        # Sometimes make it false
        is_true = random.choice([True, False])
        
        if not is_true:
            # Modify statement to make it false
            statement = statement.replace("is", "is not")
            statement = statement.replace("are", "are not")
        
        question_text = f"True or False: {statement}"
        question_text = self.simplify_text(question_text)
        
        return GeneratedQuestion(
            question_id=f"TF_{random.randint(1000, 9999)}",
            type=QuestionType.TRUE_FALSE.value,
            question_text=question_text,
            correct_answer="True" if is_true else "False",
            cognitive_level=cognitive.value,
            source_text=context[:200],
            explanation="Look in your textbook for information about this topic."
        )
    
    def generate_fill_blank(self, context: str, topic: str, cognitive: CognitiveLevel) -> GeneratedQuestion:
        """Generate a fill-in-the-blank question."""
        
        words = context.split()
        
        # Find a key word to blank out
        key_words = [w for w in words if len(w) > 4 and w[0].isupper()]
        
        if not key_words:
            key_words = [w for w in words if len(w) > 4]
        
        if not key_words:
            key_word = topic.title()
        else:
            key_word = random.choice(key_words[:5])
        
        # Create question
        if cognitive == CognitiveLevel.RECALL:
            question_text = f"______ is an important place in Mauritius."
        elif cognitive == CognitiveLevel.COMPREHENSION:
            question_text = f"______ is related to {topic} in Mauritius."
        else:
            question_text = f"Tell me the name of something important about {topic}: ______"
        
        return GeneratedQuestion(
            question_id=f"FILL_{random.randint(1000, 9999)}",
            type=QuestionType.FILL_BLANK.value,
            question_text=question_text,
            correct_answer=key_word.strip('.,!?'),
            cognitive_level=cognitive.value,
            source_text=context[:200],
            explanation=f"The answer is mentioned in the chapter about {topic}."
        )
    
    def generate_short_answer(self, context: str, topic: str, cognitive: CognitiveLevel) -> GeneratedQuestion:
        """Generate a short answer question."""
        
        if cognitive == CognitiveLevel.RECALL:
            question_text = f"Name one thing you learned about {topic} in Mauritius."
        elif cognitive == CognitiveLevel.COMPREHENSION:
            question_text = f"Explain in your own words what {topic} means for Mauritius."
        else:
            question_text = f"How would you use what you learned about {topic} in your daily life?"
        
        question_text = self.simplify_text(question_text)
        
        # Create a model answer
        answer_words = context.split()[:30]
        model_answer = " ".join(answer_words) + "."
        
        return GeneratedQuestion(
            question_id=f"SHORT_{random.randint(1000, 9999)}",
            type=QuestionType.SHORT_ANSWER.value,
            question_text=question_text,
            correct_answer=self.simplify_text(model_answer),
            cognitive_level=cognitive.value,
            source_text=context[:200],
            explanation="Use information from your textbook to answer."
        )
    
    def generate_image_essential(self, context: str, topic: str, 
                                 images: List[Dict], cognitive: CognitiveLevel) -> GeneratedQuestion:
        """Generate a question that requires an image to answer."""
        
        if not images:
            return self.generate_mcq(context, topic, cognitive)
        
        image = random.choice(images)
        
        if cognitive == CognitiveLevel.RECall:
            question_text = f"Look at the picture. What do you see in this image from {topic}?"
        elif cognitive == CognitiveLevel.COMPREHENSION:
            question_text = f"Look at the picture. What is happening in this image about {topic}?"
        else:
            question_text = f"Look at the picture. How does this image help us understand {topic}?"
        
        return GeneratedQuestion(
            question_id=f"IMG_{random.randint(1000, 9999)}",
            type=QuestionType.IMAGE_ESSENTIAL.value,
            question_text=question_text,
            image_filename=image.get("filename", ""),
            image_required=True,
            cognitive_level=cognitive.value,
            source_text=context[:200],
            source_page=image.get("page", 0),
            source_name=image.get("source", ""),
            explanation="Look carefully at the picture to find the answer."
        )
    
    def generate_visual_reasoning(self, context: str, topic: str,
                                  images: List[Dict], cognitive: CognitiveLevel) -> GeneratedQuestion:
        """Generate a visual reasoning question (compare/identify)."""
        
        if len(images) < 2:
            return self.generate_image_essential(context, topic, images, cognitive)
        
        img1, img2 = random.sample(images, 2)
        
        if cognitive == CognitiveLevel.COMPREHENSION:
            question_text = f"Look at both pictures. How are they related to {topic}?"
        else:
            question_text = f"Look at the pictures. What is the same about both images of {topic}?"
        
        return GeneratedQuestion(
            question_id=f"VIS_{random.randint(1000, 9999)}",
            type=QuestionType.VISUAL_REASONING.value,
            question_text=question_text,
            image_filename=img1.get("filename", ""),
            image_required=True,
            cognitive_level=cognitive.value,
            source_text=context[:200],
            explanation="Compare both pictures carefully."
        )
    
    def generate_very_short(self, context: str, topic: str, cognitive: CognitiveLevel) -> GeneratedQuestion:
        """Generate a very short structured question (1-2 sentences)."""
        
        words = context.split()
        
        if cognitive == CognitiveLevel.RECALL:
            templates = [
                f"State one fact about {topic}.",
                f"Name the {topic} in Mauritius.",
                f"What is one important thing about {topic}?"
            ]
        elif cognitive == CognitiveLevel.COMPREHENSION:
            templates = [
                f"Explain {topic} in one sentence.",
                f"What do you know about {topic}?",
                f"Describe {topic} briefly."
            ]
        else:
            templates = [
                f"How is {topic} useful to Mauritius?",
                f"Give one example of {topic}.",
                f"What role does {topic} play in our daily life?"
            ]
        
        question_text = random.choice(templates)
        question_text = self.simplify_text(question_text)
        
        # Extract key answer from context
        key_words = [w for w in words[:20] if len(w) > 3]
        model_answer = " ".join(key_words[:8]) + "."
        
        return GeneratedQuestion(
            question_id=f"VSHORT_{random.randint(1000, 9999)}",
            type=QuestionType.VERY_SHORT.value,
            question_text=question_text,
            correct_answer=self.simplify_text(model_answer),
            cognitive_level=cognitive.value,
            source_text=context[:200],
            explanation="Give a brief answer in 1-2 sentences."
        )
    
    def generate_image_labeling(self, context: str, topic: str,
                                images: List[Dict], cognitive: CognitiveLevel) -> GeneratedQuestion:
        """Generate an image-based labeling question."""
        
        if not images:
            return self.generate_mcq(context, topic, cognitive)
        
        image = random.choice(images)
        
        # Extract potential labels from context
        words = context.split()
        potential_labels = [w for w in words if len(w) > 3 and w[0].isupper()]
        
        if not potential_labels:
            potential_labels = ["Place A", "Place B", "Place C", "Feature"]
        
        labels = random.sample(potential_labels[:4], min(4, len(potential_labels)))
        
        question_text = f"Look at the picture and label the parts related to {topic}. Drag the correct label to each numbered area."
        
        return GeneratedQuestion(
            question_id=f"LABEL_{random.randint(1000, 9999)}",
            type=QuestionType.IMAGE_LABELING.value,
            question_text=question_text,
            options=labels,
            correct_answer=labels[0] if labels else "Feature A",
            image_filename=image.get("filename", ""),
            image_required=True,
            cognitive_level=cognitive.value,
            source_text=context[:200],
            source_page=image.get("page", 0),
            source_name=image.get("source", ""),
            explanation="Look at the image and identify the labeled parts."
        )
    
    def generate_drag_drop_text(self, context: str, topic: str, cognitive: CognitiveLevel) -> GeneratedQuestion:
        """Generate a drag and drop text question."""
        
        words = context.split()
        
        # Extract key terms
        key_terms = [w for w in words if len(w) > 4][:8]
        
        if len(key_terms) < 4:
            key_terms = ["Mauritius", "Port Louis", "Sugar", "Island", "Ocean", "Beach"]
        
        # Shuffle for distractors
        shuffled = key_terms.copy()
        random.shuffle(shuffled)
        
        question_text = f"Drag and drop the correct words to complete the sentence about {topic}."
        correct_sequence = key_terms[:4]
        
        return GeneratedQuestion(
            question_id=f"DRAG_{random.randint(1000, 9999)}",
            type=QuestionType.DRAG_DROP_TEXT.value,
            question_text=question_text,
            options=shuffled,
            correct_answer=";".join(correct_sequence),
            cognitive_level=cognitive.value,
            source_text=context[:200],
            explanation="Drag the correct words to complete the sentence."
        )
    
    def generate_drag_drop_image(self, context: str, topic: str,
                                  images: List[Dict], cognitive: CognitiveLevel) -> GeneratedQuestion:
        """Generate a drag and drop image question."""
        
        if len(images) < 2:
            return self.generate_image_labeling(context, topic, images, cognitive)
        
        # Select 2-4 images
        selected_images = random.sample(images, min(4, len(images)))
        
        question_text = f"Drag and drop the correct image that shows {topic}."
        
        return GeneratedQuestion(
            question_id=f"DRAGIMG_{random.randint(1000, 9999)}",
            type=QuestionType.DRAG_DROP_IMAGE.value,
            question_text=question_text,
            correct_answer=selected_images[0].get("filename", ""),
            image_filename=selected_images[0].get("filename", ""),
            image_required=True,
            cognitive_level=cognitive.value,
            source_text=context[:200],
            explanation="Drag the correct image to answer the question."
        )
    
    def generate_question(self, topic: str, qtype: Optional[QuestionType] = None,
                         cognitive: Optional[CognitiveLevel] = None) -> GeneratedQuestion:
        """Generate a single question for a topic."""
        
        # Get context from RAG
        retrieval_results = self.retriever.retrieve_all(topic, text_top_k=3, image_top_k=5)
        
        context = ""
        if retrieval_results["text_results"]:
            context = retrieval_results["text_results"][0]["content"]
        
        images = retrieval_results.get("image_results", [])
        
        # Random question type if not specified
        if not qtype:
            qtype = random.choice(list(QuestionType))
        
        # Random cognitive level if not specified
        if not cognitive:
            cognitive = random.choice(list(CognitiveLevel))
        
        # Generate based on type
        if qtype == QuestionType.MCQ:
            return self.generate_mcq(context, topic, cognitive)
        elif qtype == QuestionType.TRUE_FALSE:
            return self.generate_true_false(context, topic, cognitive)
        elif qtype == QuestionType.FILL_BLANK:
            return self.generate_fill_blank(context, topic, cognitive)
        elif qtype == QuestionType.VERY_SHORT:
            return self.generate_very_short(context, topic, cognitive)
        elif qtype == QuestionType.SHORT_ANSWER:
            return self.generate_short_answer(context, topic, cognitive)
        elif qtype == QuestionType.IMAGE_LABELING:
            return self.generate_image_labeling(context, topic, images, cognitive)
        elif qtype == QuestionType.IMAGE_ESSENTIAL:
            return self.generate_image_essential(context, topic, images, cognitive)
        elif qtype == QuestionType.VISUAL_REASONING:
            return self.generate_visual_reasoning(context, topic, images, cognitive)
        elif qtype == QuestionType.DRAG_DROP_TEXT:
            return self.generate_drag_drop_text(context, topic, cognitive)
        elif qtype == QuestionType.DRAG_DROP_IMAGE:
            return self.generate_drag_drop_image(context, topic, images, cognitive)
        else:
            return self.generate_mcq(context, topic, cognitive)
    
    def generate_quiz(self, topic: str, num_questions: int = 5,
                      include_images: bool = True) -> Dict[str, Any]:
        """Generate a complete quiz for a topic."""
        
        questions = []
        
        # Ensure variety in question types and cognitive levels
        question_types = list(QuestionType)
        cognitive_levels = list(CognitiveLevel)
        
        for i in range(num_questions):
            qtype = question_types[i % len(question_types)]
            cognitive = cognitive_levels[i % len(cognitive_levels)]
            
            # Skip image questions if not requested
            if not include_images and qtype in [QuestionType.IMAGE_ESSENTIAL, QuestionType.VISUAL_REASONING]:
                qtype = QuestionType.MCQ
            
            question = self.generate_question(topic, qtype, cognitive)
            questions.append(question)
        
        # Get source citations
        retrieval_results = self.retriever.retrieve_all(topic)
        citations = self.retriever.get_source_citations(retrieval_results)
        
        return {
            "topic": topic,
            "num_questions": num_questions,
            "questions": [q.__dict__ for q in questions],
            "citations": citations,
            "total_marks": num_questions * 10  # 10 marks per question
        }


def main():
    """Test the generator."""
    
    from enhanced_retriever import EnhancedRetriever
    
    # Initialize retriever
    retriever = EnhancedRetriever()
    
    # Initialize generator
    generator = LLMBasedGenerator(retriever)
    
    # Generate questions for a topic
    topic = "Port Louis"
    
    print("=" * 60)
    print(f"GENERATING QUESTIONS FOR: {topic}")
    print("=" * 60)
    
    quiz = generator.generate_quiz(topic, num_questions=5)
    
    print(f"\nTopic: {quiz['topic']}")
    print(f"Questions: {quiz['num_questions']}")
    print(f"Total Marks: {quiz['total_marks']}")
    
    for i, q in enumerate(quiz['questions'], 1):
        print(f"\n--- Question {i} ---")
        print(f"Type: {q['type']}")
        print(f"Cognitive Level: {q['cognitive_level']}")
        print(f"Question: {q['question_text']}")
        if q['options']:
            print(f"Options: {q['options']}")
        print(f"Answer: {q['correct_answer']}")
        if q['image_filename']:
            print(f"Image: {q['image_filename']}")
    
    print("\n\nSources:")
    for cit in quiz['citations']:
        print(f"  - {cit}")


if __name__ == "__main__":
    main()
