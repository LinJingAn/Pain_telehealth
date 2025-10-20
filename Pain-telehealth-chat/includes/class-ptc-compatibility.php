<?php
if (!defined('ABSPATH')) exit;

/**
 * Handles compatibility with common WordPress themes and plugins
 */
class PTC_Compatibility {
    
    public function __construct() {
        add_action('wp_head', [$this, 'add_compatibility_fixes'], 999);
        add_action('wp_footer', [$this, 'add_mobile_viewport_fix'], 999);
    }
    
    /**
     * Add CSS fixes for common theme/plugin conflicts
     */
    public function add_compatibility_fixes() {
        ?>
        <style id="ptc-compatibility-css">
            /* Reset common conflicting styles */
            #ptc-fab *, 
            #ptc-container *, 
            #ptc-btn *, 
            #ptc-iframe * {
                animation: none !important;
                transform: none !important;
                transition: none !important;
                box-sizing: border-box !important;
            }
            
            /* Re-enable our animations */
            #ptc-iframe {
                transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
            }
            
            #ptc-btn {
                transition: transform 0.2s ease, box-shadow 0.2s ease !important;
            }
            
            #ptc-btn img.ptc-bot-icon {
                transition: opacity 0.2s ease, transform 0.2s ease !important;
            }
            
            /* Prevent common link/button style inheritance */
            #ptc-btn {
                text-decoration: none !important;
                text-transform: none !important;
                letter-spacing: normal !important;
                font-style: normal !important;
                text-shadow: none !important;
            }
            
            /* Fix for themes that set global link colors */
            #ptc-btn:link,
            #ptc-btn:visited,
            #ptc-btn:hover,
            #ptc-btn:active {
                color: #fff !important;
                text-decoration: none !important;
            }
            
            /* Prevent overflow issues from parent elements */
            body:has(#ptc-container) {
                position: relative;
            }
            
            /* Fix for themes with aggressive z-index */
            #ptc-fab {
                z-index: 999998 !important;
            }
            
            #ptc-container {
                z-index: 999997 !important;
            }
            
            /* Mobile-specific fixes */
            @media only screen and (max-width: 480px) {
                /* Ensure the container is above everything on mobile */
                #ptc-container {
                    z-index: 999999 !important;
                }
                
                /* Prevent mobile menu/header conflicts */
                #ptc-container[style*="display: block"] {
                    z-index: 999999 !important;
                }
            }
            
            /* Fix for common page builders (Elementor, Divi, etc.) */
            .elementor #ptc-fab,
            .et-db #ptc-fab,
            .vc_row #ptc-fab,
            [data-elementor-type] #ptc-fab {
                z-index: 999998 !important;
            }
            
            /* Fix for WooCommerce cart/checkout overlays */
            .woocommerce #ptc-fab,
            .woocommerce-page #ptc-fab {
                z-index: 999998 !important;
            }
            
            /* Prevent interference from lazy loading plugins */
            #ptc-btn img {
                opacity: 1 !important;
                visibility: visible !important;
            }
        </style>
        <?php
    }
    
    /**
     * Add mobile viewport and touch event fixes
     */
    public function add_mobile_viewport_fix() {
        ?>
        <script id="ptc-mobile-fixes">
        (function() {
            'use strict';
            
            // Prevent double-tap zoom on button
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
            
            // Fix for iOS viewport height issues
            if (/iPhone|iPad|iPod/.test(navigator.userAgent)) {
                window.addEventListener('resize', function() {
                    var vh = window.innerHeight * 0.01;
                    document.documentElement.style.setProperty('--vh', vh + 'px');
                });
                
                // Set initial value
                var vh = window.innerHeight * 0.01;
                document.documentElement.style.setProperty('--vh', vh + 'px');
            }
            
            // Prevent scroll issues on Android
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

