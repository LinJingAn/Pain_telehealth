<?php
if (!defined('ABSPATH')) exit;

function ptc_get_option($key = null, $default = null) {
    $opts = get_option(PTC_OPTION_KEY, []);
    if ($key === null) return $opts;
    return isset($opts[$key]) ? $opts[$key] : $default;
}

function ptc_bool($val) {
    return (int)!!$val;
}

function ptc_sanitize_color($color) {
    $color = trim($color);
    return preg_match('/^#([A-Fa-f0-9]{3}){1,2}$/', $color) ? $color : '#0a6cff';
}
