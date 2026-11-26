// SA Zips. The only script on the site, and none of it comes from anyone else.
// It makes the month picker and the zip box go to a page, and runs the share,
// print and copy buttons. Without it every page still reads the same.
(function () {
  var form = document.querySelector("form.controls");
  if (form) {
    var month = form.querySelector("select");
    var zip = form.querySelector("input");
    month.addEventListener("change", function () { window.location.href = month.value; });
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var value = zip.value.trim();
      if (/^[0-9]{5}$/.test(value)) window.location.href = form.dataset.root + value + "/" + form.dataset.month;
    });
  }

  function copy(text, button) {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(text).then(function () {
      var label = button.textContent;
      if (!button.dataset.done) return;
      button.textContent = button.dataset.done;
      window.setTimeout(function () { button.textContent = label; }, 2000);
    });
  }

  document.addEventListener("click", function (event) {
    var button = event.target.closest("[data-do]");
    if (!button) return;
    var what = button.dataset.do;
    if (what === "print") window.print();
    if (what === "share") {
      // The phone's own share sheet where there is one; otherwise the link is copied.
      if (navigator.share) navigator.share({ title: document.title, url: window.location.href }).catch(function () {});
      else copy(window.location.href, button);
    }
    if (what === "copy") {
      var page = document.getElementById("page-text");
      if (page) copy(page.textContent, button);
    }
  });
})();
