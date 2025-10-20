<?php
/**
 * Plugin Name: Pain Telehealth Chatbot
 * Description: Embeds the AI chatbot UI on the site via floating widget or shortcode, with admin settings.
 * Version: 1.0.1
 * Author: Jason
 * Requires at least: 5.8
 * Requires PHP: 7.4
 * Text Domain: ptc
 * 
 * Changelog:
 * 1.0.1 - Fixed CSS conflicts with themes/plugins, improved mobile responsiveness, enhanced click handling
 * 1.0.0 - Initial release
 */

if (!defined('ABSPATH')) exit;

define('PTC_VERSION', '1.0.1');
define('PTC_FILE', __FILE__);
define('PTC_DIR', plugin_dir_path(__FILE__));
define('PTC_URL', plugin_dir_url(__FILE__));
define('PTC_OPTION_KEY', 'ptc_options');

require_once PTC_DIR . 'includes/helpers.php';
require_once PTC_DIR . 'includes/class-ptc-admin.php';
require_once PTC_DIR . 'includes/class-ptc-frontend.php';
require_once PTC_DIR . 'includes/class-ptc-compatibility.php';

register_activation_hook(__FILE__, function () {
    $defaults = [
        'mode'                   => 'iframe',
        'iframe_src'             => 'https://pain-telehealth.vercel.app/',
        'button_text'            => 'Chat',
        'enable_floating_button' => 1,
        'open_on_load'           => 0,
        'position'               => 'right',
        'theme_color'            => '#0a6cff',
        'width'                  => 400,
        'height'                 => 560,
        'z_index'                => 9999,
        'language'               => 'pt',
        'show_motivation'        => 1,
        'api_base_url'           => '',
        'site_name'              => get_bloginfo('name'),
    ];
    $current = get_option(PTC_OPTION_KEY, []);
    update_option(PTC_OPTION_KEY, wp_parse_args($current, $defaults));
});

add_action('plugins_loaded', function () {
    new PTC_Admin();
    new PTC_Frontend();
    new PTC_Compatibility();
});

add_filter('plugin_action_links_' . plugin_basename(__FILE__), function ($links) {
    $url = admin_url('options-general.php?page=ptc-settings');
    array_unshift($links, '<a href="' . esc_url($url) . '">' . esc_html__('Settings', 'ptc') . '</a>');
    return $links;
});
