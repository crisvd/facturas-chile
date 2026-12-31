# How AI was used in this repository

This project was built in a pair-programming session with an AI assistant (Claude, Anthropic), working from the repository owner's goals; the commit history declares it with `Co-Authored-By` trailers. The assistant wrote the code, the synthetic data generator, the tests and the documentation.

**What AI does NOT do here:** by default no language model reads the invoices. The `regex` extractor and every validation rule are plain code. The `ollama` and `gemini` extractors are optional and were tested only with a fake HTTP transport.

**How correctness is checked:** unit tests, an evaluation on 45 synthetic invoices and 16 hard layouts written after a review found that the first extractor approved wrong readings. The author of the data and of the code is the same, so none of this proves performance on real invoices.
