<?php
if (!defined('ABSPATH')) exit;

class PTC_Admin {
    public function __construct() {
        add_action('admin_menu', [$this,'menu']);
        add_action('admin_init', [$this,'settings']);
    }

    public function menu() {
        add_menu_page(
            __('Pain Telehealth Chatbot','ptc'),
            __('Pain Telehealth Chatbot','ptc'),
            'manage_options',
            'ptc-settings',
            [$this,'render'],
            'dashicons-format-chat',
            26
        );
    }

    public function settings() {
        register_setting('ptc_settings_group', PTC_OPTION_KEY, [$this,'sanitize']);

        add_settings_section('ptc_main', __('General','ptc'), '__return_false', 'ptc-settings');

        $fields = [
            ['mode','select',__('Embed Mode','ptc'),['iframe' => 'iframe']],
            ['iframe_src','text',__('Iframe URL','ptc')],
            ['enable_floating_button','checkbox',__('Enable Floating Button','ptc')],
            ['button_text','text',__('Button Text','ptc')],
            ['open_on_load','checkbox',__('Open on Page Load','ptc')],
            ['position','select',__('Position','ptc'),['right'=>'Right','left'=>'Left']],
            ['theme_color','text',__('Theme Color (hex)','ptc')],
            ['width','number',__('Widget Width (px)','ptc')],
            ['height','number',__('Widget Height (px)','ptc')],
            ['z_index','number',__('Z-Index','ptc')],
            ['language','select',__('Language','ptc'),['pt'=>'Português','en'=>'English']],
            ['show_motivation','checkbox',__('Show Motivational Texts (if provided by UI)','ptc')],
            ['api_base_url','text',__('API Base URL (optional)','ptc')],
            ['site_name','text',__('Site Name (for context)','ptc')],
        ];

        foreach ($fields as $f) {
            add_settings_field(
                'ptc_' . $f[0],
                $f[2],
                [$this,'field_cb'],
                'ptc-settings',
                'ptc_main',
                [
                    'key'   => $f[0],
                    'type'  => $f[1],
                    'extra' => isset($f[3]) ? $f[3] : []
                ]
            );
        }
    }

    public function sanitize($input) {
        $out = ptc_get_option();

        $out['mode'] = 'iframe';
        $out['iframe_src'] = esc_url_raw($input['iframe_src'] ?? '');
        if (empty($out['iframe_src'])) $out['iframe_src'] = 'https://pain-telehealth.vercel.app/';

        $out['enable_floating_button'] = ptc_bool($input['enable_floating_button'] ?? 0);
        $out['button_text'] = sanitize_text_field($input['button_text'] ?? 'Chat');
        $out['open_on_load'] = ptc_bool($input['open_on_load'] ?? 0);
        $out['position'] = in_array(($input['position'] ?? 'right'), ['right','left'], true) ? $input['position'] : 'right';
        $out['theme_color'] = ptc_sanitize_color($input['theme_color'] ?? '#0a6cff');

        $out['width']  = max(300, intval($input['width'] ?? 400));
        $out['height'] = max(420, intval($input['height'] ?? 560));
        $out['z_index'] = max(1000, intval($input['z_index'] ?? 9999));

        $out['language'] = in_array(($input['language'] ?? 'pt'), ['pt','en'], true) ? $input['language'] : 'pt';
        $out['show_motivation'] = ptc_bool($input['show_motivation'] ?? 1);

        $out['api_base_url'] = esc_url_raw($input['api_base_url'] ?? '');
        $out['site_name'] = sanitize_text_field($input['site_name'] ?? get_bloginfo('name'));

        return $out;
    }

    public function field_cb($args) {
        $opts = ptc_get_option();
        $key  = $args['key'];
        $type = $args['type'];
        $val  = isset($opts[$key]) ? $opts[$key] : '';
        $name = PTC_OPTION_KEY . '[' . esc_attr($key) . ']';

        if ($type === 'text') {
            printf('<input type="text" name="%s" value="%s" class="regular-text" />', esc_attr($name), esc_attr($val));
        } elseif ($type === 'number') {
            printf('<input type="number" name="%s" value="%s" class="small-text" />', esc_attr($name), esc_attr($val));
        } elseif ($type === 'checkbox') {
            printf('<label><input type="checkbox" name="%s" value="1" %s /> %s</label>',
                esc_attr($name),
                checked($val, 1, false),
                ''
            );
        } elseif ($type === 'select') {
            echo '<select name="'.esc_attr($name).'">';
            foreach ($args['extra'] as $k => $label) {
                printf('<option value="%s" %s>%s</option>', esc_attr($k), selected($val, $k, false), esc_html($label));
            }
            echo '</select>';
        }
    }

    public function render() {
        if (!current_user_can('manage_options')) return;
        ?>
        <div class="wrap">
            <h1><?php esc_html_e('Pain Telehealth Chatbot', 'ptc'); ?></h1>
            <form method="post" action="options.php">
                <?php
                settings_fields('ptc_settings_group');
                do_settings_sections('ptc-settings');
                submit_button();
                ?>
            </form>
            <hr/>
            <h2><?php esc_html_e('Usage', 'ptc'); ?></h2>
            <p><?php esc_html_e('Use the floating button (enabled above), or place the chatbot inside content with the shortcode:', 'ptc'); ?></p>
            <code>[ptc_chatbot]</code>
        </div>
        <?php
    }
}
