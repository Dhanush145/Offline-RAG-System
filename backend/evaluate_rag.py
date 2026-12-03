
from evaluation_dataset import EVALUATION_DATASET

from app.services.embedding_service import embedding_service
from app.services.vector_store import vector_store


TOP_K = 5


def calculate_precision(retrieved_ids, relevant_ids):
    if not retrieved_ids:
        return 0.0

    relevant_count = sum(
        1 for chunk_id in retrieved_ids
        if chunk_id in relevant_ids
    )

    return relevant_count / len(retrieved_ids)


def calculate_recall(retrieved_ids, relevant_ids):
    if not relevant_ids:
        return None

    relevant_count = sum(
        1 for chunk_id in retrieved_ids
        if chunk_id in relevant_ids
    )

    return relevant_count / len(relevant_ids)


def calculate_reciprocal_rank(retrieved_ids, relevant_ids):
    for rank, chunk_id in enumerate(retrieved_ids, start=1):
        if chunk_id in relevant_ids:
            return 1 / rank

    return 0.0



def evaluate_retrieval():

    precision_scores = []
    recall_scores = []
    reciprocal_ranks = []

    oos_total = 0
    oos_rejected = 0

    print("\n========== RAG RETRIEVAL EVALUATION ==========\n")

    for test in EVALUATION_DATASET:

        question = test["question"]
        relevant_ids = set(test["relevant_chunk_ids"])
        should_answer = test["should_answer"]

        query_embedding = embedding_service.generate_embeddings(
            [question]
        )

        results = vector_store.search(
            query_embedding,
            top_k=TOP_K
        )

        # Apply the same relevance threshold used by the API
        relevant_results = [
            item for item in results
            if item["similarity"] >= 0.25
        ]

        retrieved_ids = [
            item["chunk_id"] for item in relevant_results
        ]

        print(f"Question: {question}")
        print(f"Retrieved chunks: {retrieved_ids}")

        if should_answer:

            precision = calculate_precision(
                retrieved_ids,
                relevant_ids
            )

            recall = calculate_recall(
                retrieved_ids,
                relevant_ids
            )

            reciprocal_rank = calculate_reciprocal_rank(
                retrieved_ids,
                relevant_ids
            )

            precision_scores.append(precision)
            recall_scores.append(recall)
            reciprocal_ranks.append(reciprocal_rank)

            print(f"Precision@5: {precision:.2f}")
            print(f"Recall@5: {recall:.2f}")
            print(f"Reciprocal Rank: {reciprocal_rank:.2f}")

        else:

            oos_total += 1

            if not relevant_results:
                oos_rejected += 1

            print(
                "Out-of-scope:",
                "Correctly rejected" if not relevant_results
                else "Incorrectly accepted"
            )

        print("-" * 55)

    print("\n========== FINAL METRICS ==========")

    print(
        "Average Precision@5:",
        round(sum(precision_scores) / len(precision_scores), 3)
        if precision_scores else "N/A"
    )

    print(
        "Average Recall@5:",
        round(sum(recall_scores) / len(recall_scores), 3)
        if recall_scores else "N/A"
    )

    print(
        "MRR:",
        round(sum(reciprocal_ranks) / len(reciprocal_ranks), 3)
        if reciprocal_ranks else "N/A"
    )

    print(
        "Out-of-scope rejection rate:",
        f"{oos_rejected}/{oos_total}"
    )


if __name__ == "__main__":

    if vector_store.index.ntotal == 0:
        raise RuntimeError(
            "No indexed documents found."
        )

    evaluate_retrieval()
