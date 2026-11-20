/* Project specific Javascript goes here. */
(function ($) {
  "use strict"; // Start of use strict

  // Navigation drawer of phones and tablets
  var $body = $("body");
  var $nav = $("#app-nav");
  var $openButton = $("[data-app-nav-open]");

  function setNavOpen(open) {
    $body.toggleClass("app-nav-open", open);
    $(".app-nav-backdrop").prop("hidden", !open);
    $openButton.attr("aria-expanded", open ? "true" : "false");
    if (open) {
      $nav.find("a, button").filter(":visible").first().trigger("focus");
    } else {
      $openButton.trigger("focus");
    }
  }

  $openButton.on("click", function () {
    setNavOpen(true);
  });
  $("[data-app-nav-close]").on("click", function () {
    setNavOpen(false);
  });
  $(document).on("keydown", function (e) {
    if (e.key === "Escape" && $body.hasClass("app-nav-open")) {
      setNavOpen(false);
    }
  });

  // the user menu closes when clicking elsewhere
  $(document).on("click", function (e) {
    $(".app-nav-user[open]").filter(function () {
      return !this.contains(e.target);
    }).prop("open", false);
  });

  // Scroll to top button appear
  $(document).on('scroll', function() {
    var scrollDistance = $(this).scrollTop();
    if (scrollDistance > 100) {
      $('.scroll-to-top').fadeIn();
    } else {
      $('.scroll-to-top').fadeOut();
    }
  });

  // Smooth scrolling using jQuery easing
  $(document).on('click', 'a.scroll-to-top', function(e) {
    var $anchor = $(this);
    $('html, body').stop().animate({
      scrollTop: ($($anchor.attr('href')).offset().top)
    }, 1000, 'easeInOutExpo');
    e.preventDefault();
  });

})(jQuery); // End of use strict
