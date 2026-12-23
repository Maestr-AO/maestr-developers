# Check a local copy

Run from the repository root on a machine with Node.js 22+, Python 3.10+, PHP 8.2+ with cURL and Composer. Use a disposable environment. The automated checks below use simulated data. They need no API keys, bank account or merchant account.

## Libraries, examples and API contract

```sh
node --test libraries/node/test/*.test.js
PYTHONPATH=libraries/python/src python3 -B -m unittest discover -s libraries/python/tests
PYTHONPATH=libraries/python/src python3 -B -m unittest discover -s tests
composer --working-dir=libraries/php dump-autoload --no-plugins --no-scripts
php libraries/php/tests/client.php
```

The contract tests check that the Postman environment contains no values, every request maps to a public operation, redirects stay off and the test amount is in piastres. The [order tests](test_fulfillment.py) use one temporary SQLite file per test and real signed fixture events. Twelve copies of the same receipt plus another event for the same payment must yield one job. A failed job insert must undo the receipt and order update. Retrying that event must work.

## Check a Node.js preview before staging

Use a clean checkout of the reviewed commit and the versions of Node.js and npm used by the [manual staging workflow](../.github/workflows/publish-npm.yml). Node.js 26.15.1 includes npm 11.21.3. Package a temporary copy so that local file permissions do not affect the archive.

```sh
out="$(mktemp -d)"
cp -R libraries/node "$out/node"
(
  set -eu
  cd "$out/node"
  chmod 0644 LICENSE README.md index.js index.d.ts package.json
  npm pack --ignore-scripts --pack-destination "$out"
)
shasum -a 256 "$out"/maestr-checkout-*.tgz
```

Install the archive in an empty project. Run the Node.js tests against the installed `@maestr/checkout` import and check that your TypeScript example compiles. Record the tested version and SHA-256 for review. The workflow verifies the archive against that SHA-256 before staging. A maintainer must approve the preview on npm before developers can install it.

## Laravel

In a disposable Laravel 12 or 13 application, follow the [package installation instructions](../libraries/laravel/README.md). From this repository, run the adapter checks with the full path to the test application’s autoloader.

```sh
php libraries/laravel/tests/receiver.php /path/to/test-app/vendor/autoload.php
```

## Before connecting a store

1. Check the [API definition](../api/openapi.json) against the [published version](https://pay.maestr.com/openapi.json). Review changes before updating the snapshot. Test the libraries from their packaged archives in a clean application.
2. Use a dedicated test workspace. Register a staging HTTPS webhook, send a test event and check that no order was modified.
3. Run a [test checkout](../postman/README.md) and repeat creation with the same ID and payload. Both calls must identify one payment. Use a different ID for each new order.
4. Simulate success and failure. Check a return before delivery, a retry after a lost acknowledgement and a cancelled order. A return alone must leave a pending order unpaid. Only a verified, matching payment can queue fulfillment.
5. Confirm that request bodies, keys, private checkout links and populated Postman exports stay out of shared files and logs.

Running the local checks cannot establish delivery to a public webhook, readiness of live credentials or approval to distribute the packages.
