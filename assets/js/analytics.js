(function () {
  var productionHosts = ["spearlinkcyber.com.au", "www.spearlinkcyber.com.au"];
  if (productionHosts.indexOf(window.location.hostname) === -1) {
    return;
  }

  var measurementId = "G-KKDT09HNP7";
  var dataLayer = window.dataLayer = window.dataLayer || [];

  window.gtag = window.gtag || function () {
    dataLayer.push(arguments);
  };

  window.gtag("js", new Date());
  window.gtag("config", measurementId);

  var googleTag = document.createElement("script");
  googleTag.async = true;
  googleTag.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(measurementId);
  document.head.appendChild(googleTag);
}());
