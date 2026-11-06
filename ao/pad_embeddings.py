"""LiteLLM hook: zero-pad Bedrock embeddings (1536) to the 2048 dimensions Auto-Ontology hardcodes.
Zero padding leaves cosine similarity unchanged, so search results are identical."""
from litellm.integrations.custom_logger import CustomLogger

DIM = 2048


class PadEmbeddings(CustomLogger):
    async def async_post_call_success_hook(self, data, user_api_key_dict, response):
        for item in getattr(response, "data", None) or []:
            vec = item["embedding"] if isinstance(item, dict) else getattr(item, "embedding", None)
            if isinstance(vec, list) and vec and isinstance(vec[0], float) and len(vec) < DIM:
                vec.extend([0.0] * (DIM - len(vec)))
        return response


pad = PadEmbeddings()
