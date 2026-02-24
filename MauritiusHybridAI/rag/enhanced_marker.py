"""
Enhanced Question Marker
Evaluates student answers for various question types with detailed feedback.
Supports MCQ, True/False, Fill-in-blanks, Short Answer, Matching, and Ordering.
"""

import re
import json
import os
from typing import List, Dict, Any, Optional, Tuple
from difflib import SequenceMatcher


class AnswerMarker:
    """
    Marks student answers with detailed feedback.
    Designed for ages 7-9 with forgiving matching.
    """
    
    def __init__(self, tolerance: float = 0.7):
        self.tolerance = tolerance  # Similarity threshold for fuzzy matching
        
        # Mauritius-specific keyword mappings
        self.acceptable_answers = {
            'port louis': ['port louis', 'portlouis', 'la ville port'],
            'moka': ['moka'],
            'pamplemousses': ['pamplemousses', 'pamplemousse'],
            'curepipe': ['curepipe'],
            'quatre bornes': ['quatre bornes', 'q.b.'],
            'vacoas': ['vacoas', 'vacoas-phoenix'],
            'beau bassin': ['beau bassin', 'beaubassin'],
            'rose hill': ['rose hill'],
            'rupee': ['rupee', 'rupees', 'rs', 'mur'],
            'flag': ['flag', 'dragon', 'dodo'],
            'dodo': ['dodo', 'dodos'],
            'sugar cane': ['sugar cane', 'sugarcane', 'cane', 'sugar'],
            'tea': ['tea', 'tealeaves'],
            'independence': ['independence', 'free', '1968'],
            'le morne': ['le morne', 'lemorne', 'le morne brabant'],
            'chamarel': ['chamarel', 'chamarel waterfall'],
            'ile aux cerfs': ['ile aux cerfs', 'ileauxcerfs', 'cerfs island']
        }
    
    def normalize_answer(self, text: str) -> str:
        """Normalize answer text for comparison."""
        text = text.lower().strip()
        # Remove punctuation
        text = re.sub(r'[.,!?;:\'\"-]', '', text)
        # Remove extra whitespace
        text = ' '.join(text.split())
        return text
    
    def fuzzy_match(self, student_answer: str, correct_answer: str) -> float:
        """Calculate similarity between two answers."""
        norm_student = self.normalize_answer(student_answer)
        norm_correct = self.normalize_answer(correct_answer)
        
        # Exact match
        if norm_student == norm_correct:
            return 1.0
        
        # Check acceptable variations
        for key, variations in self.acceptable_answers.items():
            if any(v in norm_student for v in variations):
                if any(v in norm_correct for v in variations):
                    return 1.0
        
        # Fuzzy matching
        ratio = SequenceMatcher(None, norm_student, norm_correct).ratio()
        return ratio
    
    def check_mcq(self, student_answer: str, correct_answer: str, 
                  options: List[str]) -> Dict[str, Any]:
        """Check MCQ answer."""
        
        # Normalize answer
        student_norm = self.normalize_answer(student_answer)
        correct_norm = self.normalize_answer(correct_answer)
        
        # Check if selected option matches correct answer
        is_correct = student_norm == correct_norm
        
        # Also check if answer is in options
        selected_option = None
        for opt in options:
            if self.normalize_answer(opt) == student_norm:
                selected_option = opt
                break
        
        if selected_option == correct_answer:
            is_correct = True
            feedback = "✓ Correct! Well done!"
        elif student_norm in [self.normalize_answer(o) for o in options]:
            # Selected wrong option
            is_correct = False
            feedback = f"✗ The correct answer is {correct_answer}. Try again next time!"
        else:
            is_correct = False
            feedback = "Please select one of the options given."
        
        return {
            "is_correct": is_correct,
            "student_answer": student_answer,
            "correct_answer": correct_answer,
            "feedback": feedback,
            "marks": 10 if is_correct else 0
        }
    
    def check_true_false(self, student_answer: str, correct_answer: str) -> Dict[str, Any]:
        """Check True/False answer."""
        
        student_norm = self.normalize_answer(student_answer)
        correct_norm = self.normalize_answer(correct_answer)
        
        # Accept various true/false variations
        true_answers = ['true', 't', 'yes', 'y']
        false_answers = ['false', 'f', 'no', 'n']
        
        is_correct = False
        
        if student_norm in true_answers and correct_norm == 'true':
            is_correct = True
            feedback = "✓ Correct! True is the right answer."
        elif student_norm in false_answers and correct_norm == 'false':
            is_correct = True
            feedback = "✓ Correct! False is the right answer."
        elif student_norm in true_answers and correct_norm == 'false':
            feedback = f"✗ The correct answer is False. Look at your textbook again!"
        elif student_norm in false_answers and correct_norm == 'true':
            feedback = f"✗ The correct answer is True. Read the text carefully!"
        else:
            feedback = "Please answer True or False."
        
        return {
            "is_correct": is_correct,
            "student_answer": student_answer,
            "correct_answer": correct_answer,
            "feedback": feedback,
            "marks": 10 if is_correct else 0
        }
    
    def check_fill_blank(self, student_answer: str, correct_answer: str) -> Dict[str, Any]:
        """Check fill-in-the-blank answer."""
        
        # Use fuzzy matching for more forgiving evaluation
        similarity = self.fuzzy_match(student_answer, correct_answer)
        
        is_correct = similarity >= self.tolerance
        
        if is_correct:
            feedback = f"✓ Correct! The answer is '{correct_answer}'."
        else:
            # Try to provide helpful feedback
            feedback = f"✗ The correct answer is '{correct_answer}'. Keep learning!"
        
        return {
            "is_correct": is_correct,
            "student_answer": student_answer,
            "correct_answer": correct_answer,
            "similarity": similarity,
            "feedback": feedback,
            "marks": 10 if is_correct else 0
        }
    
    def check_short_answer(self, student_answer: str, correct_answer: str) -> Dict[str, Any]:
        """Check short answer question."""
        
        # For short answers, check if key concepts are present
        student_norm = self.normalize_answer(student_answer)
        correct_norm = self.normalize_answer(correct_answer)
        
        # Calculate similarity
        similarity = self.fuzzy_match(student_answer, correct_answer)
        
        # For children, be more lenient
        if similarity >= 0.6:
            marks = 10
            is_correct = True
            feedback = "✓ Excellent! Your answer is correct."
        elif similarity >= 0.4:
            marks = 5
            is_correct = False
            feedback = "✓ Partially correct! You've got the main idea."
        else:
            marks = 0
            is_correct = False
            feedback = f"✗ The expected answer is: {correct_answer[:100]}..."
        
        return {
            "is_correct": is_correct,
            "student_answer": student_answer,
            "correct_answer": correct_answer[:100] + "...",
            "similarity": similarity,
            "feedback": feedback,
            "marks": marks
        }
    
    def check_matching(self, student_matches: Dict[str, str], 
                      correct_matches: Dict[str, str]) -> Dict[str, Any]:
        """Check matching question."""
        
        correct_count = 0
        total_count = len(correct_matches)
        
        detailed_results = {}
        
        for key, correct_value in correct_matches.items():
            student_value = student_matches.get(key, "")
            is_match = self.normalize_answer(student_value) == self.normalize_answer(correct_value)
            
            if is_match:
                correct_count += 1
            
            detailed_results[key] = {
                "student": student_value,
                "correct": correct_value,
                "is_correct": is_match
            }
        
        # Calculate marks (10 marks for each correct match)
        marks = int((correct_count / total_count) * total_count * 10) if total_count > 0 else 0
        is_correct = correct_count == total_count
        
        if is_correct:
            feedback = "✓ Perfect! All matches are correct!"
        elif correct_count > total_count / 2:
            feedback = f"✓ Good job! You got {correct_count} out of {total_count} correct."
        else:
            feedback = f"Keep practicing! You got {correct_count} out of {total_count} correct."
        
        return {
            "is_correct": is_correct,
            "correct_count": correct_count,
            "total_count": total_count,
            "detailed_results": detailed_results,
            "feedback": feedback,
            "marks": marks
        }
    
    def check_ordering(self, student_order: List[str], 
                      correct_order: List[str]) -> Dict[str, Any]:
        """Check ordering question."""
        
        # Normalize both lists
        student_norm = [self.normalize_answer(x) for x in student_order]
        correct_norm = [self.normalize_answer(x) for x in correct_order]
        
        correct_count = 0
        total_count = len(correct_order)
        
        detailed_results = []
        
        for i, (student, correct) in enumerate(zip(student_norm, correct_norm), 1):
            is_correct = student == correct
            if is_correct:
                correct_count += 1
            
            detailed_results.append({
                "position": i,
                "student_item": student_order[i-1],
                "correct_item": correct_order[i-1],
                "is_correct": is_correct
            })
        
        marks = int((correct_count / total_count) * total_count * 10) if total_count > 0 else 0
        is_correct = correct_count == total_count
        
        if is_correct:
            feedback = "✓ Perfect! The order is correct!"
        elif correct_count > total_count / 2:
            feedback = f"✓ Good job! {correct_count} out of {total_count} positions are correct."
        else:
            feedback = f"Keep trying! {correct_count} out of {total_count} positions are correct."
        
        return {
            "is_correct": is_correct,
            "correct_count": correct_count,
            "total_count": total_count,
            "detailed_results": detailed_results,
            "feedback": feedback,
            "marks": marks
        }
    
    def check_image_label(self, student_answer: str, expected_labels: List[str]) -> Dict[str, Any]:
        """Check image labeling question."""
        
        student_norm = self.normalize_answer(student_answer)
        
        # Check if answer matches any expected label
        is_correct = False
        matched_label = ""
        
        for label in expected_labels:
            if self.fuzzy_match(student_answer, label) >= self.tolerance:
                is_correct = True
                matched_label = label
                break
        
        if is_correct:
            feedback = f"✓ Correct! The image shows {matched_label}."
        else:
            feedback = f"✗ The correct answer is one of: {', '.join(expected_labels[:3])}"
        
        return {
            "is_correct": is_correct,
            "student_answer": student_answer,
            "expected_labels": expected_labels,
            "matched_label": matched_label,
            "feedback": feedback,
            "marks": 10 if is_correct else 0
        }
    
    def check_answer(self, question_type: str, student_answer: Any,
                    correct_answer: str, options: Optional[List[str]] = None,
                    extra_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Main method to check any type of answer."""
        
        if question_type in ["MCQ", "Multiple Choice"]:
            return self.check_mcq(student_answer, correct_answer, options or [])
        
        elif question_type in ["True/False", "True False", "TF"]:
            return self.check_true_false(student_answer, correct_answer)
        
        elif question_type in ["Fill in the Blank", "Fill", "Fill Blank", "FILL"]:
            return self.check_fill_blank(student_answer, correct_answer)
        
        elif question_type in ["Short Answer", "Short", "SHORT"]:
            return self.check_short_answer(student_answer, correct_answer)
        
        elif question_type in ["Matching", "MATCH"]:
            return self.check_matching(student_answer, correct_answer)
        
        elif question_type in ["Ordering", "ORDER"]:
            return self.check_ordering(student_answer, correct_answer)
        
        elif question_type in ["Image Label", "Image-Essential", "IMG"]:
            expected = extra_data.get("expected_labels", [correct_answer]) if extra_data else [correct_answer]
            return self.check_image_label(student_answer, expected)
        
        else:
            # Default: use fill-in-blank logic
            return self.check_fill_blank(student_answer, correct_answer)
    
    def mark_quiz(self, questions: List[Dict], answers: List[Any]) -> Dict[str, Any]:
        """Mark a complete quiz."""
        
        results = []
        total_marks = 0
        earned_marks = 0
        
        for i, (question, answer) in enumerate(zip(questions, answers)):
            qtype = question.get("type", "")
            correct = question.get("correct_answer", "")
            options = question.get("options")
            
            result = self.check_answer(qtype, answer, correct, options)
            results.append({
                "question_num": i + 1,
                "question_id": question.get("question_id", ""),
                "question_text": question.get("question_text", ""),
                "type": qtype,
                **result
            })
            
            earned_marks += result.get("marks", 0)
            total_marks += 10
        
        percentage = (earned_marks / total_marks * 100) if total_marks > 0 else 0
        
        # Generate feedback message
        if percentage >= 90:
            grade = "Excellent!"
            feedback = "🌟 Outstanding! You are a star!"
        elif percentage >= 70:
            grade = "Great Job!"
            feedback = "👍 Well done! Keep up the good work!"
        elif percentage >= 50:
            grade = "Good Effort!"
            feedback = "✓ Nice work! Keep practicing to get better!"
        else:
            grade = "Keep Trying!"
            feedback = "📚 Don't give up! Read your textbook and try again!"
        
        return {
            "results": results,
            "total_marks": total_marks,
            "earned_marks": earned_marks,
            "percentage": round(percentage, 1),
            "grade": grade,
            "feedback": feedback,
            "passed": percentage >= 50
        }


def main():
    """Test the marker."""
    
    marker = AnswerMarker()
    
    print("=" * 60)
    print("TESTING ANSWER MARKER")
    print("=" * 60)
    
    # Test MCQ
    print("\n1. Testing MCQ:")
    result = marker.check_mcq("Option A", "Option A", ["Option A", "Option B", "Option C", "Option D"])
    print(f"   Answer: Option A, Expected: Option A")
    print(f"   Result: {result}")
    
    # Test True/False
    print("\n2. Testing True/False:")
    result = marker.check_true_false("True", "True")
    print(f"   Answer: True, Expected: True")
    print(f"   Result: {result}")
    
    # Test Fill-in-blank
    print("\n3. Testing Fill-in-blank:")
    result = marker.check_fill_blank("Port Louis", "Port Louis")
    print(f"   Answer: Port Louis, Expected: Port Louis")
    print(f"   Result: {result}")
    
    # Test fuzzy matching
    print("\n4. Testing Fuzzy Matching:")
    result = marker.check_fill_blank("port louis", "Port Louis")
    print(f"   Answer: port louis, Expected: Port Louis")
    print(f"   Result: {result}")
    
    # Test full quiz
    print("\n5. Testing Full Quiz:")
    questions = [
        {
            "question_id": "Q1",
            "type": "MCQ",
            "question_text": "What is the capital of Mauritius?",
            "correct_answer": "Port Louis",
            "options": ["Port Louis", "Curepipe", "Quatre Bornes", "Vacoas"]
        },
        {
            "question_id": "Q2",
            "type": "True/False",
            "question_text": "Mauritius gained independence in 1968.",
            "correct_answer": "True"
        },
        {
            "question_id": "Q3",
            "type": "Fill in the Blank",
            "question_text": "______ is a famous bird from Mauritius.",
            "correct_answer": "Dodo"
        }
    ]
    
    answers = ["Port Louis", "True", "dodo"]
    
    quiz_result = marker.mark_quiz(questions, answers)
    
    print(f"\nQuiz Results:")
    print(f"  Total Marks: {quiz_result['total_marks']}")
    print(f"  Earned Marks: {quiz_result['earned_marks']}")
    print(f"  Percentage: {quiz_result['percentage']}%")
    print(f"  Grade: {quiz_result['grade']}")
    print(f"  Feedback: {quiz_result['feedback']}")


if __name__ == "__main__":
    main()
