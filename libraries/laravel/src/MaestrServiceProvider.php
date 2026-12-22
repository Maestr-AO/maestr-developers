<?php
declare(strict_types=1);

namespace Maestr\Laravel;

use Illuminate\Support\ServiceProvider;
use Maestr\Checkout\Client;

final class MaestrServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        $this->mergeConfigFrom(__DIR__ . '/../config/maestr.php', 'maestr');

        // Resolve per use so a worker never reuses another request's client.
        $this->app->bind(Client::class, static function ($app): Client {
            $settings = $app['config']->get('maestr');
            return new Client(
                (string) ($settings['api_key'] ?? ''),
                (string) ($settings['workspace_id'] ?? ''),
                (string) ($settings['environment'] ?? 'test')
            );
        });
        $this->app->bind(WebhookReceiver::class, static function ($app): WebhookReceiver {
            $settings = $app['config']->get('maestr');
            return new WebhookReceiver(
                $app->make(Client::class),
                (string) ($settings['webhook_secret'] ?? ''),
                (string) ($settings['api_key'] ?? '')
            );
        });
    }

    public function boot(): void
    {
        if ($this->app->runningInConsole()) {
            $this->publishes([__DIR__ . '/../config/maestr.php' => $this->app->configPath('maestr.php')], 'maestr-config');
        }
    }
}
