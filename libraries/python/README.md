# InstaPay by Maestr for Python

This preview supports Python 3.10 and later with no runtime dependencies. Install in a virtual environment. From the repository root, run `python -m pip install ./libraries/python`. For a published preview on PyPI, use `python -m pip install --pre maestr`. The package name is `maestr` and the Python import is `maestr_checkout`.

Use test credentials on your server. The example checks whether the payment method is available for EGP 125.35.

```python
import os
from maestr_checkout import Maestr

client = Maestr(api_key=os.environ["MAESTR_API_KEY"],
                workspace_id=os.environ["MAESTR_WORKSPACE_ID"],
                environment="test")
quote = client.availability(12535)
```

Call `create_payment` with a server-owned price in piastres. Before redirecting, save the intent ID and reference with the order. Use `confirm_payment` with the **original bytes**, timestamp, signature, endpoint secret and stored order. Enforce unique event and fulfillment identifiers in your database. A browser return cannot confirm payment.

Catch `MaestrError` for `code`, optional HTTP `status` and `retryable`. Reuse the original unchanged order on a retry. Never log secrets or private checkout URLs. [Integration guide](https://www.maestr.com/developers/instapay-api/)
