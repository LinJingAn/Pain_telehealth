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

        wp_enqueue_style('ptc-chatbot-style', PTC_URL . 'assets/css/chatbot.css', [], PTC_VERSION);
        wp_enqueue_script('ptc-chatbot', PTC_URL . 'assets/js/chatbot.js', [], PTC_VERSION, true);

        $config = [
            'mode'          => $opts['mode'],
            'iframeSrc'     => $opts['iframe_src'],
            'buttonText'    => $opts['button_text'],
            'openOnLoad'    => (bool)$opts['open_on_load'],
            'position'      => $opts['position'],
            'themeColor'    => $opts['theme_color'],
            'width'         => (int)$opts['width'],
            'height'        => (int)$opts['height'],
            'zIndex'        => (int)$opts['z_index'],
            'language'      => $opts['language'],
            'showMotivation'=> (bool)$opts['show_motivation'],
            'apiBaseUrl'    => $opts['api_base_url'],
            'siteName'      => $opts['site_name'],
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
