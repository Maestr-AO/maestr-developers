/// <reference types="node" />
export type Environment = 'test' | 'live';
export type PaymentStatus = 'pending' | 'success' | 'failed' | 'canceled' | 'refunded';
export type Problem = 'configuration' | 'input' | 'workspace' | 'order' | 'checkout' | 'closed' | 'event' | 'signature' | 'review' | 'network' | 'http' | 'response' | 'mismatch';
export class MaestrError extends Error {
  constructor(code: Problem, status?: number);
  readonly code: Problem;
  readonly status?: number;
  readonly retryable: boolean;
}
export interface NewPayment {
  merchant_order_id: string;
  /** Positive integer piastres, excluding customer-paid processing fees. */
  amount: number;
  success_url: string;
  cancel_url: string;
  locale?: 'ar' | 'en';
}
export interface StoredOrder {
  workspace_id: string;
  environment: Environment;
  merchant_order_id: string;
  payment_intent_id: string;
  payment_reference: string;
  amount: number;
  currency: 'EGP';
}
export interface Payment {
  id: string;
  /** Customer total in piastres, separate from the order principal. */
  amount_charged: number;
  processing_fee_amount?: number;
  merchant_order_id: string;
  amount: number;
  currency: 'EGP';
  payment_reference: string;
  payment_environment: Environment;
  checkout_url: string | null;
  status: PaymentStatus;
  metadata: {maestr_workspace: string};
  [key: string]: unknown;
}
export interface Workspace {
  id: string;
  is_active: true;
  payment_environment: Environment;
  currency: 'EGP';
  allowed_payment_methods: string[];
  [key: string]: unknown;
}
export interface Availability {
  available: boolean;
  method?: 'instapay';
  max_amount?: number;
  expires_at: string;
  principal_amount: number;
  amount: number;
  currency: 'EGP';
  processing_fee_amount: number;
  payment_environment: Environment;
  reasons: string[];
  [key: string]: unknown;
}
export interface VerifiedEvent {
  source: 'maestr';
  type: string;
  event_reference: string;
  environment: Environment;
  livemode: boolean;
  data: Record<string, unknown>;
  [key: string]: unknown;
}
export interface PaymentProof {
  event_reference: string;
  merchant_order_id: string;
  payment_intent_id: string;
  payment_reference: string;
}
export function verifyWebhook(raw: Buffer, timestamp: string, signature: string, secret: string): VerifiedEvent;
export class Maestr {
  constructor(options: {apiKey: string, workspaceId: string, environment?: Environment});
  workspace(): Promise<Workspace>;
  availability(amount: number): Promise<Availability>;
  createPayment(order: NewPayment): Promise<Payment & {status: 'pending', checkout_url: string}>;
  getPayment(id: string): Promise<Payment & {checkout_url: null}>;
  confirmPayment(raw: Buffer, timestamp: string, signature: string, secret: string, order: StoredOrder): Promise<PaymentProof>;
}
