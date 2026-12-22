<?php
declare(strict_types=1);

// Run with the Composer autoloader of a Laravel test app containing both local packages.
use Illuminate\Config\Repository;
use Illuminate\Foundation\Application;
use Illuminate\Http\Request;
use Maestr\Checkout\Client;
use Maestr\Checkout\MaestrException;
use Maestr\Laravel\MaestrServiceProvider;
use Maestr\Laravel\WebhookReceiver;

require $argv[1] ?? dirname(__DIR__) . '/vendor/autoload.php';

$checks = 0;
function check(bool $condition): void
{
    global $checks;
    if (!$condition) {
        throw new RuntimeException('Failed after ' . $checks . ' checks');
    }
    ++$checks;
}
function mustFail(Closure $fn): void
{
    try {
        $fn();
    } catch (MaestrException $error) {
        check(in_array($error->reason, ['event', 'configuration', 'signature', 'order'], true));
        return;
    }
    throw new RuntimeException('Expected exception');
}
$app = new Application(dirname(__DIR__));
$key = bin2hex(random_bytes(20));
$secret = bin2hex(random_bytes(32));
$config = new Repository(['maestr' => ['workspace_id' => 'shop', 'api_key' => $key, 'webhook_secret' => $secret]]);
$app->instance('config', $config);
$app->register(MaestrServiceProvider::class);
check($config->get('maestr.environment') === 'test');
check($app->make(Client::class) !== $app->make(Client::class));
$receiver = $app->make(WebhookReceiver::class);
check(!str_contains(print_r($receiver, true), $secret));
$time = (string) time();
$id = 'MWE-20261201-123456ABCDEF';
$body = json_encode(['id' => $id, 'event_reference' => $id, 'source' => 'maestr', 'type' => 'endpoint.test',
    'data' => ['status' => 'test'], 'environment' => 'test', 'livemode' => false], JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT);
$sig = 'sha256=' . hash_hmac('sha256', $time . '.' . $body, $secret);
$headers = ['HTTP_X_MAESTR_TIMESTAMP' => $time, 'HTTP_X_MAESTR_SIGNATURE' => $sig, 'CONTENT_TYPE' => 'application/json'];
$make = static fn($method, $raw) => Request::create('/payments/notification', $method, [], [], [], $headers, $raw);
$request = $make('POST', $body);
check($receiver->verify($request)['event_reference'] === $id);
mustFail(fn() => $receiver->confirmPayment($request, []));
mustFail(fn() => $receiver->verify($make('GET', $body)));
mustFail(fn() => $receiver->verify($make('POST', $body . ' ')));
$request->headers->set('X-Maestr-Signature', [$sig, $sig]);
mustFail(fn() => $receiver->verify($request));
$config->set('maestr.webhook_secret', $key);
mustFail(fn() => $app->make(WebhookReceiver::class));
$config->set('maestr.webhook_secret', '');
mustFail(fn() => $app->make(WebhookReceiver::class));
$config->set('maestr.workspace_id', '');
mustFail(fn() => $app->make(Client::class));
echo $checks, ' checks passed on Laravel ', $app->version(), PHP_EOL;
