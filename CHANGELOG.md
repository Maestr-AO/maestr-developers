# Changes

## Developer preview

- Added the merchant API snapshot and a Postman collection with seven guided requests.
- Added Node, PHP, Laravel and Python server integrations, plus a test-only cURL example.
- Added workspace checks, exact EGP amounts, safe order retries, signed webhook verification and clear handling of uncertain outcomes.
- Checkout examples now stop if a quote expires or the buyer’s total including fees exceeds the InstaPay limit. The libraries recheck the total before returning a checkout link.
- Added an atomic SQLite fulfillment example and tests for duplicate notifications and queue failures.

The source and libraries use the MIT license. [Node.js 0.1.0-preview.1](https://www.npmjs.com/package/@maestr/checkout/v/0.1.0-preview.1) is on npm. [Python 0.1.0a1](https://pypi.org/project/maestr/0.1.0a1/) is on PyPI. PHP and Laravel v0.1.0-alpha1 are available on Packagist. The [README](README.md) includes install commands in English and Arabic.
