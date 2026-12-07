"""Run the frozen mutation campaign with the additive verifier copy."""
from pathlib import Path

import mutation_campaign


if __name__ == "__main__":
    mutation_campaign.INDEPENDENT = Path(__file__).with_name("independent_verify.py")
    raise SystemExit(mutation_campaign.main())
