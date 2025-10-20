<?php
if (!defined('ABSPATH')) exit;

class PTC_Frontend {
    public function __construct() {
        add_action('wp_enqueue_scripts', [$this,'assets']);
        add_action('wp_footer', [$this,'render_floating_widget']);
        add_shortcode('ptc_chatbot', [$this,'shortcode']);
    }

    public function assets() {
        $opts = ptc_get_option();

        // Enqueue styles with higher specificity to prevent theme conflicts
        wp_enqueue_style(
            'ptc-chatbot-style',
            PTC_URL . 'assets/css/chatbot.css',
            [],
            PTC_VERSION,
            'all'
        );
        
        // Add inline CSS for additional isolation if needed
        $inline_css = '
        /* Additional CSS isolation for plugin */
        #ptc-fab, #ptc-container, #ptc-btn, #ptc-iframe {
            -webkit-font-smoothing: antialiased;
            -moz-osx-font-smoothing: grayscale;
        }
        /* Prevent theme interference */
        #ptc-btn a, #ptc-btn button {
            all: unset !important;
        }
        ';
        wp_add_inline_style('ptc-chatbot-style', $inline_css);

        // Enqueue script with proper dependencies
        wp_enqueue_script(
            'ptc-chatbot',
            PTC_URL . 'assets/js/chatbot.js',
            [],
            PTC_VERSION,
            [
                'strategy' => 'defer',
                'in_footer' => true
            ]
        );

        $config = [
            'mode'          => $opts['mode'],
            'iframeSrc'     => esc_url_raw($opts['iframe_src']),
            'buttonText'    => sanitize_text_field($opts['button_text']),
            'openOnLoad'    => (bool)$opts['open_on_load'],
            'position'      => sanitize_text_field($opts['position']),
            'themeColor'    => sanitize_hex_color($opts['theme_color']),
            'width'         => (int)$opts['width'],
            'height'        => (int)$opts['height'],
            'zIndex'        => (int)$opts['z_index'],
            'language'      => sanitize_text_field($opts['language']),
            'showMotivation'=> (bool)$opts['show_motivation'],
            'apiBaseUrl'    => !empty($opts['api_base_url']) ? esc_url_raw($opts['api_base_url']) : '',
            'siteName'      => sanitize_text_field($opts['site_name']),
            'pluginUrl'     => PTC_URL,
            'botIconUrl'    => PTC_URL . 'assets/images/chat-img.svg',
            'closeIconUrl'  => PTC_URL . 'assets/images/cancel-img.svg',
            'nonce'         => wp_create_nonce('ptc_nonce'),
        ];

        wp_localize_script('ptc-chatbot', 'PTC_CONFIG', $config);
    }

    public function render_floating_widget() {
        $opts = ptc_get_option();
        if (empty($opts['enable_floating_button'])) return;

        echo '<div id="ptc-fab" aria-live="polite"></div>';
        echo '<div id="ptc-container" role="dialog" aria-modal="false" aria-label="Chatbot"></div>';
    }

    public function shortcode($atts = []) {
        $opts = shortcode_atts([
            'width'  => ptc_get_option('width', 400),
            'height' => ptc_get_option('height', 560),
        ], $atts);

        $src = esc_url(ptc_get_option('iframe_src'));
        $w   = (int)$opts['width'];
        $h   = (int)$opts['height'];

        ob_start(); ?>
        <div class="ptc-shortcode-wrapper" style="max-width:<?php echo $w; ?>px;">
            <iframe class="ptc-iframe-embedded"
                src="<?php echo $src; ?>"
                width="<?php echo $w; ?>"
                height="<?php echo $h; ?>"
                style="border:none;border-radius:12px;box-shadow:0 4px 20px rgba(0,0,0,.15);"
                loading="lazy"
                referrerpolicy="no-referrer-when-downgrade"
                ></iframe>
        </div>
        <?php
        return ob_get_clean();
    }
}
