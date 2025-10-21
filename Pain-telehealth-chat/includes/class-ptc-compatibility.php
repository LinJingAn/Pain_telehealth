<?php
if (!defined('ABSPATH')) exit;

class PTC_Compatibility {
    
    public function __construct() {
        add_action('wp_head', [$this, 'add_compatibility_fixes'], 999);
        add_action('wp_footer', [$this, 'add_mobile_viewport_fix'], 999);
    }
    
    public function add_compatibility_fixes() {
        ?>
        <style id="ptc-compatibility-css">
            #ptc-fab *, 
            #ptc-container *, 
            #ptc-btn *, 
            #ptc-iframe * {
                animation: none !important;
                transform: none !important;
                transition: none !important;
                box-sizing: border-box !important;
            }
            
            #ptc-iframe {
                transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
            }
            
            #ptc-btn {
                transition: transform 0.2s ease, box-shadow 0.2s ease !important;
            }
            
            #ptc-btn img.ptc-bot-icon {
                transition: opacity 0.2s ease, transform 0.2s ease !important;
            }
            
            #ptc-btn {
                text-decoration: none !important;
                text-transform: none !important;
                letter-spacing: normal !important;
                font-style: normal !important;
                text-shadow: none !important;
            }
            
            #ptc-btn:link,
            #ptc-btn:visited,
            #ptc-btn:hover,
            #ptc-btn:active {
                color: #fff !important;
                text-decoration: none !important;
            }
            
            body:has(#ptc-container) {
                position: relative;
            }
            
            #ptc-fab {
                z-index: 999998 !important;
            }
            
            #ptc-container {
                z-index: 999997 !important;
            }
            
            @media only screen and (max-width: 480px) {
                #ptc-container {
                    z-index: 999999 !important;
                }
                
                #ptc-container[style*="display: block"] {
                    z-index: 999999 !important;
                }
            }
            
            .elementor #ptc-fab,
            .et-db #ptc-fab,
            .vc_row #ptc-fab,
            [data-elementor-type] #ptc-fab {
                z-index: 999998 !important;
            }
            
            .woocommerce #ptc-fab,
            .woocommerce-page #ptc-fab {
                z-index: 999998 !important;
            }
            
            #ptc-btn img {
                opacity: 1 !important;
                visibility: visible !important;
            }
        </style>
        <?php
    }
    
    public function add_mobile_viewport_fix() {
        ?>
        <script id="ptc-mobile-fixes">
        (function() {
            'use strict';
            
            if ('ontouchstart' in window || navigator.maxTouchPoints) {
                document.addEventListener('DOMContentLoaded', function() {
                    var btn = document.getElementById('ptc-btn');
                    if (btn) {
                        btn.addEventListener('touchstart', function(e) {
                            e.preventDefault();
                        }, { passive: false });
                        
                        btn.addEventListener('touchend', function(e) {
                            e.preventDefault();
                            e.stopPropagation();
                            btn.click();
                        }, { passive: false });
                    }
                });
            }
            
            if (/iPhone|iPad|iPod/.test(navigator.userAgent)) {
                window.addEventListener('resize', function() {
                    var vh = window.innerHeight * 0.01;
                    document.documentElement.style.setProperty('--vh', vh + 'px');
                });
                
                var vh = window.innerHeight * 0.01;
                document.documentElement.style.setProperty('--vh', vh + 'px');
            }
            
            if (/Android/.test(navigator.userAgent)) {
                document.addEventListener('DOMContentLoaded', function() {
                    var container = document.getElementById('ptc-container');
                    if (container) {
                        container.addEventListener('touchmove', function(e) {
                            var iframe = document.getElementById('ptc-iframe');
                            if (iframe && iframe.style.display === 'block' && e.target === container) {
                                e.preventDefault();
                            }
                        }, { passive: false });
                    }
                });
            }
        })();
        </script>
        <?php
    }
}

