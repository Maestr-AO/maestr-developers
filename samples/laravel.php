<?php
declare(strict_types=1);

use Illuminate\Http\Request;
use Maestr\Checkout\Client;
use Maestr\Laravel\WebhookReceiver;

// Resolve Client and WebhookReceiver with Laravel's service container.
function startLaravelCheckout(Client $client, array $storedOrder): array
{
    if (config('maestr.environment') !== 'test') {
        throw new RuntimeException('Use a test workspace for this example.');
    }
    $quote = $client->availability($storedOrder['amount']);
    if (!$quote['available']) {
        return ['available' => false, 'reasons' => $quote['reasons']];
    }
    return ['available' => true, 'payment' => $client->createPayment($storedOrder)];
}

function handleNotification(Request $request, WebhookReceiver $receiver, callable $findStoredOrder): ?array
{
    $event = $receiver->verify($request);
    if ($event['type'] !== 'payment.status_changed' || ($event['data']['status'] ?? '') !== 'success') {
        return null;
    }
    if (config('maestr.environment') !== 'test') {
        throw new RuntimeException('Use a test workspace for this example.');
    }
    $order = $findStoredOrder(config('maestr.workspace_id'), 'test', $event['payment_intent_id']);
    return $receiver->confirmPayment($request, $order);
}
