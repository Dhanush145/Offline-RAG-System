
EVALUATION_DATASET = [
    {
        "question": "Which sorting algorithms are included in the syllabus?",
        "relevant_chunk_ids": [2],
        "expected_keywords": [
            "selection sort",
            "bubble sort",
            "insertion sort"
        ],
        "should_answer": True
    },
    {
        "question": "What topics are included in machine learning?",
        "relevant_chunk_ids": [3, 4],
        "expected_keywords": [
            "supervised learning",
            "unsupervised learning",
            "regression",
            "clustering"
        ],
        "should_answer": True
    },
    {
        "question": "Which probability distributions are included?",
        "relevant_chunk_ids": [0, 1],
        "expected_keywords": [
            "normal distribution",
            "t-distribution",
            "chi-squared"
        ],
        "should_answer": True
    },
    {
        "question": "Who is the current CEO of Google?",
        "relevant_chunk_ids": [],
        "expected_keywords": [],
        "should_answer": False
    }
]
