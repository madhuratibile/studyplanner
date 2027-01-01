import re
import random


def generate_questions(text, pdf, count=10):
    sentences = re.split(r'(?<=[.!?])\s+', text)
    sentences = [
        s.strip() for s in sentences
        if len(s.split()) >= 7
    ]

    questions = []
    used = set()

    words_by_sentence = [
        re.findall(r'\b[A-Za-z][A-Za-z-]{3,}\b', s)
        for s in sentences
    ]

    all_words = list(dict.fromkeys(
        word for words in words_by_sentence for word in words
    ))

    for sentence, words in zip(sentences, words_by_sentence):
        if len(questions) >= count:
            break

        if not words:
            continue

        # Fill in the blanks
        answer = max(words, key=len)

        if answer.lower() not in used and len(all_words) >= 4:
            question_text = re.sub(
                r'\b' + re.escape(answer) + r'\b',
                '________',
                sentence,
                count=1
            )

            distractors = [
                w for w in all_words
                if w.lower() != answer.lower()
            ]

            if len(distractors) >= 3:
                options = random.sample(distractors, 3) + [answer]
                random.shuffle(options)

                questions.append({
                    "pdf": pdf,
                    "question": question_text,
                    "question_type": "fill_blank",
                    "options": options,
                    "correct_option": "ABCD"[options.index(answer)],
                })
                used.add(answer.lower())

        # Definition-based questions
        if len(questions) < count:
            questions.append({
                "pdf": pdf,
                "question": "Which statement is given in the PDF?",
                "question_type": "definition",
                "options": [
                    sentence[:200],
                    "This information is not stated in the PDF.",
                    "The opposite of the given statement.",
                    "None of these statements."
                ],
                "correct_option": "A",
            })

        # True / False questions
        if len(questions) < count:
            questions.append({
                "pdf": pdf,
                "question": "True or False: " + sentence[:200],
                "question_type": "true_false",
                "options": [
                    "True",
                    "False",
                    "Not given",
                    "Cannot determine"
                ],
                "correct_option": "A",
            })

    return questions[:count]
