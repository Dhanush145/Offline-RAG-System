
import ollama


class LLMService:

    def __init__(self):
        self.model_name = "qwen2.5:3b"

    def generate_answer(
        self,
        question: str,
        retrieved_chunks: list[dict]
    ) -> str:

        if not retrieved_chunks:
            return "I could not find relevant information in the uploaded documents."

        # Prepare context with source identifiers
        context_parts = []

        for index, chunk in enumerate(retrieved_chunks, start=1):

            context_parts.append(
                f"""
[SOURCE {index}]
Document: {chunk['filename']}
Page: {chunk['page']}
Content:
{chunk['text']}
"""
            )

        context = "\n".join(context_parts)

        system_prompt = """
You are an assistant for an offline document question-answering system.

RULES:
1. Answer using ONLY the provided document context.
2. Do not invent facts or use outside knowledge.
3. If the answer is not available in the context,
   clearly say that the uploaded documents do not contain
   sufficient information.
4. Explain the answer clearly and concisely.
5. Cite supporting sources using [SOURCE 1], [SOURCE 2], etc.
6. Do not create citations that are not present in the context.
"""

        user_prompt = f"""
DOCUMENT CONTEXT:
{context}

USER QUESTION:
{question}

Provide an answer based only on the document context.
Include source identifiers in your answer.
"""

        response = ollama.chat(
            model=self.model_name,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            options={
                "temperature": 0.1
            }
        )

        return response["message"]["content"]


# Shared LLM instance
llm_service = LLMService()
