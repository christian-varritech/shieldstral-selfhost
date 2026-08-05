# Shieldstral Self-Hosted: Open-Weights Multimodal Moderation

**Stop paying $15-30K/month for API moderation. Run Mistral's 3B Shieldstral model on your own infrastructure for ~$800/month.**

Mistral just released [Shieldstral](https://mistral.ai/news/shieldstral/), a 3B open-weights model for multimodal content moderation. This repo gives you everything to deploy it in production with Kubernetes + vLLM.

## Why This Matters

Content moderation is expensive. Most startups use Perspective API, Hive, or custom GPT-4 pipelines costing $0.002-0.01 per request. At scale (5M requests/day), that's **$10-50K/month**.

Shieldstral changes the game:
- ✅ **3B parameters** - runs on a single A10G or 2x T4
- ✅ **Multimodal** - text + image moderation in one model
- ✅ **Open weights** - no vendor lock-in, full control
- ✅ **SOTA accuracy** - beats GPT-4o on moderation benchmarks

## Quick Start

```bash
# One-command deploy
./deploy.sh

# Test the endpoint
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "mistralai/Shieldstral-3B",
    "messages": [{"role": "user", "content": "This is spam content..."}]
  }'
```

## What's Inside

- `terraform/` - GKE cluster + GPU node pool (or AWS EKS equivalent)
- `kubernetes/` - vLLM deployment, HPA, service mesh
- `src/` - Python inference server with batching
- `benchmarks/` - Cost comparison vs. API providers
- `GUIDE.md` - Full deployment guide + troubleshooting

## Cost Breakdown

| Provider | Cost/Month (5M req/day) |
|----------|------------------------|
| Perspective API | $15,000 |
| Hive Moderation | $25,000 |
| GPT-4o Pipeline | $45,000 |
| **Shieldstral Self-Hosted** | **$800** |

*See `benchmarks/cost-analysis.md` for detailed math*

## License

MIT - Fork it, modify it, ship it.

**Author:** Varritech | christian@varritech.com

---

**Bold ideas wait for no one.** 🚀
