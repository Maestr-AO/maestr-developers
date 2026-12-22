# InstaPay by Maestr for Laravel

This provider supports Laravel 12 and 13. Install both local packages in a disposable test application. Adapt these two relative paths to your project and merge the entries into its existing Composer configuration.

```json
{
  "repositories": [
    {"type":"path","url":"../libraries/php","options":{"versions":{"maestr/checkout":"0.1.0-alpha1"}}},
    {"type":"path","url":"../libraries/laravel","options":{"versions":{"maestr/laravel":"0.1.0-alpha1"}}}
  ],
  "require": {
    "maestr/checkout":"0.1.0-alpha1",
    "maestr/laravel":"0.1.0-alpha1"
  }
}
```

Run `composer update maestr/checkout maestr/laravel`. Laravel discovers `Maestr\Laravel\MaestrServiceProvider`. Set `MAESTR_API_KEY`, `MAESTR_WORKSPACE_ID`, `MAESTR_ENVIRONMENT=test` and a separate `MAESTR_WEBHOOK_SECRET` in your server secret manager. Refresh your configuration cache after a change.

Inject `Maestr\Checkout\Client` and `Maestr\Laravel\WebhookReceiver`. Define an HTTPS POST route for notifications in your app’s API routes. This package registers no routes, tables, jobs or middleware exceptions. Do not disable CSRF protection globally. Read the Laravel request through `verify` and pass it with the previously stored order to `confirmPayment` for successful payment events.

Use the returned evidence in a database transaction with unique event and fulfillment keys. A browser return only shows the order’s status. Resolve credentials server-side per workspace. Do not let a request header choose your store or secret. [Integration guide](https://www.maestr.com/developers/instapay-api/)
