<?php
declare(strict_types=1);

use Maestr\Checkout\Client;
use Maestr\Checkout\Webhook;

// Load this file after your application's Composer autoloader.
function testClient(): Client
{
    return new Client((string) getenv('MAESTR_API_KEY'), (string) getenv('MAESTR_WORKSPACE_ID'), 'test');
}

function startCheckout(array $storedOrder): array
{
    $client = testClient();
    $quote = $client->availability($storedOrder['amount']);
    if (!$quote['available']) {
        return ['available' => false, 'reasons' => $quote['reasons']];
    }
    // Save the payment identity before using checkout_url.
    return ['available' => true, 'payment' => $client->createPayment($storedOrder)];
}

function notification(string $raw, string $timestamp, string $signature, callable $findStoredOrder): ?array
{
    $secret = (string) getenv('MAESTR_WEBHOOK_SECRET');
    $event = Webhook::verify($raw, $timestamp, $signature, $secret);
    if ($event['type'] !== 'payment.status_changed' || ($event['data']['status'] ?? '') !== 'success') {
        return null;
    }
    $order = $findStoredOrder(getenv('MAESTR_WORKSPACE_ID'), 'test', $event['payment_intent_id']);
    return testClient()->confirmPayment($raw, $timestamp, $signature, $secret, $order);
}
