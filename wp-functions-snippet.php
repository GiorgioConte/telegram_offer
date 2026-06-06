<?php
/**
 * Aggiungi al functions.php del tema (o tema figlio).
 * Registra le meta keys per REST API cosí che n8n possa scriverle.
 * Necessario perché Rehub non espone i propri campi via REST.
 */

$offer_meta = [
    // Rehub post offer fields
    'rehub_offer_product_url',
    'rehub_offer_product_price',
    'rehub_offer_product_price_old',
    'rehub_offer_btn_text',
    'rehub_offer_discount',
    'rehub_offer_product_desc',
    'rehub_offer_disclaimer',
    'rehub_offer_name',
    'rehub_offer_product_thumb',
    'rehub_offer_logo_url',
    'rehub_offer_product_coupon',
    'rehub_offer_coupon_date',
    'rehub_offer_coupon_mask',

    // Custom fields for n8n pipeline
    'telegram_source_channel',
    'telegram_message_id',
    'offer_fingerprint',
    'offer_url',
    'offer_price',
    'offer_original_price',
];

foreach ($offer_meta as $key) {
    register_meta('post', $key, [
        'show_in_rest'  => true,
        'single'        => true,
        'type'          => 'string',
        'auth_callback' => function () { return current_user_can('edit_posts'); },
    ]);
}
