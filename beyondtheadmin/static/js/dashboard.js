/* Dashboard and company page: "to collect" bars and the earnings chart.
 *
 * Markup contract (labels come from the templates, translated):
 *   [data-collect][data-url]          amounts waiting and overdue, from OpenInvoicesView
 *     [data-collect-total] [data-collect-waiting] [data-collect-overdue]
 *     .collect-bar-waiting / .collect-bar-overdue, [data-collect-empty], [data-load-error]
 *   [data-earnings][data-url][data-year][data-current-year]   monthly earnings, from ProfitView
 *     canvas, [data-earnings-total], [data-year-label], [data-year-prev], [data-year-next]
 */
(function ($) {
  "use strict";

  var style = getComputedStyle(document.documentElement);
  var color = function (name) {
    return style.getPropertyValue(name).trim();
  };
  var amountFormat = new Intl.NumberFormat("de-CH", {minimumFractionDigits: 2, maximumFractionDigits: 2});
  var shortFormat = new Intl.NumberFormat("de-CH", {maximumFractionDigits: 0});
  var monthFormat = new Intl.DateTimeFormat(document.documentElement.lang || undefined, {month: "short"});

  // Swiss style: 12’400.00
  function formatAmount(value) {
    return amountFormat.format(Number(value) || 0);
  }

  function showLoadError($container) {
    $container.find("[data-load-error]").prop("hidden", false);
  }

  function initCollect($container) {
    $.getJSON($container.data("url"))
      .done(function (data) {
        var total = Number(data.total) || 0;
        var waiting = Number(data.waiting) || 0;
        var overdue = Number(data.overdue) || 0;
        $container.find("[data-collect-total]").text(formatAmount(total));
        $container.find("[data-collect-waiting]").text(formatAmount(waiting));
        $container.find("[data-collect-overdue]").text(formatAmount(overdue));
        $container.find("[data-collect-details]").prop("hidden", total === 0);
        $container.find("[data-collect-empty]").prop("hidden", total !== 0);
        if (total > 0) {
          $container.find(".collect-bar-waiting").css("width", (waiting / total * 100) + "%");
          $container.find(".collect-bar-overdue").css("width", (overdue / total * 100) + "%");
        }
      })
      .fail(function () {
        showLoadError($container);
      });
  }

  function initEarnings($container) {
    var currentYear = Number($container.data("current-year"));
    var year = Number($container.data("year"));
    var chart = null;
    var canvas = $container.find("canvas")[0];
    var $prev = $container.find("[data-year-prev]");
    var $next = $container.find("[data-year-next]");

    Chart.defaults.global.defaultFontFamily = color("--font-family");
    Chart.defaults.global.defaultFontColor = color("--muted");

    function draw(response) {
      var dataset = response.monthly_sums.datasets[0];
      var data = dataset.data.map(Number);
      var thisMonth = new Date().getMonth();
      // months still to come in the current year are drawn lighter
      var colors = data.map(function (value, month) {
        return year === currentYear && month > thisMonth ? color("--accent-soft") : color("--accent");
      });
      if (chart) {
        chart.destroy();
      }
      chart = new Chart(canvas.getContext("2d"), {
        type: "bar",
        data: {
          labels: response.monthly_sums.labels,
          datasets: [{label: dataset.label, data: data, backgroundColor: colors, hoverBackgroundColor: color("--ink")}]
        },
        options: {
          maintainAspectRatio: false,
          legend: {display: false},
          layout: {padding: {top: 8}},
          scales: {
            xAxes: [{
              gridLines: {display: false, drawBorder: false},
              barPercentage: 0.7,
              categoryPercentage: 0.8,
              ticks: {
                // short month names of the page language: "juin", "juil."
                callback: function (label, index) {
                  return monthFormat.format(new Date(2000, index, 1));
                }
              }
            }],
            yAxes: [{
              gridLines: {color: color("--line"), zeroLineColor: color("--line"), drawBorder: false},
              ticks: {
                beginAtZero: true,
                maxTicksLimit: 5,
                padding: 8,
                callback: function (value) {
                  return shortFormat.format(value);
                }
              }
            }]
          },
          tooltips: {
            backgroundColor: color("--ink"),
            titleFontStyle: "600",
            bodyFontStyle: "normal",
            xPadding: 12,
            yPadding: 10,
            cornerRadius: 6,
            displayColors: false,
            callbacks: {
              label: function (item) {
                return "CHF " + formatAmount(item.yLabel);
              }
            }
          }
        }
      });
    }

    function load() {
      $container.find("[data-year-label]").text(year);
      $prev.prop("disabled", false);
      $next.prop("disabled", year >= currentYear);
      $.getJSON($container.data("url"), {year: year})
        .done(function (response) {
          $container.find("[data-earnings-total]").text(formatAmount(response.total));
          draw(response);
        })
        .fail(function () {
          showLoadError($container);
        });
    }

    $prev.on("click", function () {
      year -= 1;
      load();
    });
    $next.on("click", function () {
      if (year < currentYear) {
        year += 1;
        load();
      }
    });
    load();
  }

  $(function () {
    $("[data-collect]").each(function () {
      initCollect($(this));
    });
    $("[data-earnings]").each(function () {
      initEarnings($(this));
    });

    // a single open row menu at a time, closed by Escape or a click elsewhere
    // (toggle doesn't bubble: listen while capturing)
    document.addEventListener("toggle", function (event) {
      if (event.target.classList && event.target.classList.contains("row-menu") && event.target.open) {
        $(".row-menu[open]").not(event.target).prop("open", false);
      }
    }, true);
    $(document).on("click", function (event) {
      $(".row-menu[open]").filter(function () {
        return !this.contains(event.target);
      }).prop("open", false);
    }).on("keydown", function (event) {
      if (event.key === "Escape") {
        $(".row-menu[open]").prop("open", false).find("summary").trigger("focus");
      }
    });
  });
})(jQuery);
