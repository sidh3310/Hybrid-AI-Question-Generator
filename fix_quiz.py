# Fix quiz.html - Replace the JavaScript section

with open('MauritiusHybridAI/templates/quiz.html', 'r', encoding='utf-8') as f:
    content = f.read()

old_js = '''    <script>
        let previewMode = false;
        
        // Save answers to localStorage when changed
        function saveAnswer(questionIndex, answer) {
            const answers = JSON.parse(localStorage.getItem('quizAnswers') || '{}');
            answers['q' + questionIndex] = answer;
            localStorage.setItem('quizAnswers', JSON.stringify(answers));
            
            // Visual feedback that answer was saved
            const questionDiv = document.getElementById('q' + questionIndex);
            if (questionDiv) {
                questionDiv.style.borderLeft = '4px solid #4caf50';
            }
        }
        
        // Load saved answers when page loads
        window.onload = function() {
            const savedAnswers = JSON.parse(localStorage.getItem('quizAnswers') || '{}');
            for (const [key, value] of Object.entries(savedAnswers)) {
                const qIndex = key.replace('q', '');
                const inputs = document.querySelectorAll('input[name="q' + qIndex + '_option"]');
                inputs.forEach(input => {
                    if (input.value === value) {
                        input.checked = true;
                    }
                });
                
                // Also restore other answer types
                const textInputs = document.querySelectorAll('input[name="q' + qIndex + '_fill"], textarea[name="q' + qIndex + '_text"]');
                textInputs.forEach(input => {
                    input.value = value;
                });
            }
        };
        
        // Add event listeners to all inputs
        document.addEventListener('DOMContentLoaded', function() {
            // MCQ radio buttons
            document.querySelectorAll('input[type="radio"][name$="_option"]').forEach(radio => {
                radio.addEventListener('change', function() {
                    const qIndex = this.name.replace('q', '').replace('_option', '');
                    saveAnswer(qIndex, this.value);
                });
            });
            
            // True/False radio buttons
            document.querySelectorAll('input[type="radio"][name$="_tf"]').forEach(radio => {
                radio.addEventListener('change', function() {
                    const qIndex = this.name.replace('q', '').replace('_tf', '');
                    saveAnswer(qIndex, this.value);
                });
            });
            
            // Fill in the blank inputs
            document.querySelectorAll('input[name$="_fill"]').forEach(input => {
                input.addEventListener('input', function() {
                    const qIndex = this.name.replace('q', '').replace('_fill', '');
                    saveAnswer(qIndex, this.value);
                });
            });
            
            // Text inputs
            document.querySelectorAll('textarea[name$="_text"]').forEach(textarea => {
                textarea.addEventListener('input', function() {
                    const qIndex = this.name.replace('q', '').replace('_text', '');
                    saveAnswer(qIndex, this.value);
                });
            });
        });'''

new_js = '''    <script>
        let previewMode = false;
        
        // Save answers to localStorage when changed
        function saveAnswer(questionIndex, answer) {
            const answers = JSON.parse(localStorage.getItem('quizAnswers') || '{}');
            answers['q' + questionIndex] = answer;
            localStorage.setItem('quizAnswers', JSON.stringify(answers));
            
            // Visual feedback that answer was saved
            const questionDiv = document.getElementById('q' + questionIndex);
            if (questionDiv) {
                questionDiv.style.borderLeft = '4px solid #4caf50';
            }
            
            console.log('Answer saved for Q' + questionIndex + ':', answer);
        }
        
        // Load saved answers when page loads
        window.onload = function() {
            const savedAnswers = JSON.parse(localStorage.getItem('quizAnswers') || '{}');
            for (const [key, value] of Object.entries(savedAnswers)) {
                const qIndex = key.replace('q', '');
                const inputs = document.querySelectorAll('input[name="q' + qIndex + '_option"]');
                inputs.forEach(input => {
                    if (input.value === value) {
                        input.checked = true;
                    }
                });
                
                // Also restore other answer types
                const textInputs = document.querySelectorAll('input[name="q' + qIndex + '_fill"], textarea[name="q' + qIndex + '_text"]');
                textInputs.forEach(input => {
                    input.value = value;
                });
            }
        };
        
        // Add event listeners to all inputs
        document.addEventListener('DOMContentLoaded', function() {
            // MCQ radio buttons - use click event for better compatibility
            document.querySelectorAll('input[type="radio"][name$="_option"]').forEach(radio => {
                radio.addEventListener('click', function() {
                    const qIndex = this.name.replace('q', '').replace('_option', '');
                    saveAnswer(qIndex, this.value);
                });
            });
            
            // True/False radio buttons
            document.querySelectorAll('input[type="radio"][name$="_tf"]').forEach(radio => {
                radio.addEventListener('click', function() {
                    const qIndex = this.name.replace('q', '').replace('_tf', '');
                    saveAnswer(qIndex, this.value);
                });
            });
            
            // Fill in the blank inputs
            document.querySelectorAll('input[name$="_fill"]').forEach(input => {
                input.addEventListener('input', function() {
                    const qIndex = this.name.replace('q', '').replace('_fill', '');
                    saveAnswer(qIndex, this.value);
                });
            });
            
            // Text inputs
            document.querySelectorAll('textarea[name$="_text"]').forEach(textarea => {
                textarea.addEventListener('input', function() {
                    const qIndex = this.name.replace('q', '').replace('_text', '');
                    saveAnswer(qIndex, this.value);
                });
            });
            
            // Form submission handler - validate and log all answers
            document.getElementById('quizForm').addEventListener('submit', function(e) {
                // Get all form data
                const formData = new FormData(this);
                let hasAnswers = false;
                let answerLog = 'Submitting answers:\\n';
                
                for (let [key, value] of formData.entries()) {
                    if (value.trim() !== '') {
                        hasAnswers = true;
                        answerLog += key + ' = ' + value + '\\n';
                    }
                }
                
                console.log(answerLog);
                
                if (!hasAnswers) {
                    alert('Please answer at least one question!');
                    e.preventDefault();
                }
            });
        });'''

content = content.replace(old_js, new_js)

with open('MauritiusHybridAI/templates/quiz.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed quiz.html - JavaScript updated!")
