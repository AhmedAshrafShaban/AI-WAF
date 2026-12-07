# Market Readiness

## Value proposition
Small websites and student or startup projects often have no web application firewall, because commercial tools are complex or expensive to set up. AI-WAF is a simple first check: paste a request, or send it to one API call, and get a clear answer (attack or safe) with a confidence score.

**Target users:** small website owners, developers who want a quick check of suspicious requests, and security students and trainers.

## Competitor comparison
| | AI-WAF | ModSecurity with OWASP Core Rule Set | Cloud WAFs (Cloudflare, AWS WAF) |
|---|---|---|---|
| Approach | Machine learning on request text | Hand-written rules | Managed rule sets, often with threat intelligence |
| Setup | Paste text or one API call | Install and tune on your own server | Configure through the provider |
| Attack types | Normal or Attack only | Many categories | Many categories |
| Maturity | Student prototype | Widely used and mature | Production-grade and supported |
| Cost | Free, open source | Free, open source | Paid plans (free tiers may exist) |

The table reflects general, publicly known characteristics of these products. AI-WAF is a prototype and is not as complete as them.

## Business and sustainability idea
- **Free open-source core** for learning and small projects.
- **Hosted API (freemium):** a free monthly quota, with paid tiers for higher volume, support and uptime guarantees.
- **Custom training:** retrain the model on a customer's own traffic to reduce wrong blocks.
- **Education:** workshops and lab material for security courses.
- **Sustainability:** `train_model.py` can retrain the model whenever new data is available, and the model is small enough to run on one low-cost container.

## Limitations
- Two classes only (Normal and Attack); the attack type is not identified.
- Trained on one public dataset (CSIC 2010), generated with security tools on one demo web shop; not tested on real or modern traffic.
- In our test: accuracy 91.9%, **177 of 2,118 attacks missed (about 8%)** and **98 of 1,269 normal requests blocked (about 8%)**.
- A simple Logistic Regression scored about the same (92.6%), so the more complex model gave no real gain on this data.
- The model learned from one demo web shop; very different requests (such as a link to another website) are not reliable, so a quick pattern check runs first and clean-looking requests are marked safe without the model.
- Short or unusual input may be classified less reliably.
- It does not replace a production firewall and gives no security guarantee.

## Next steps
Classify the attack type, train on more recent and real traffic, tune the decision threshold to reduce missed attacks, and add logging and a dashboard.
