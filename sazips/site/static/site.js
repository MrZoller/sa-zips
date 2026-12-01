// SA Zips. The only script on the site, and none of it comes from anyone else.
// It makes the month picker and the zip box go to a page, runs the share, print
// and copy buttons, and opens a long list. Without it every page still reads the
// same, and a long list is shown whole.
(function () {
  var form = document.querySelector("form.controls");
  if (form) {
    var month = form.querySelector("select");
    var zip = form.querySelector("input");
    month.addEventListener("change", function () { window.location.href = month.value; });
    // A page brought back from the browser's history keeps the month last picked on it. Show the page's own month
    // again, so the picker says where the reader is and picking that other month a second time still goes there.
    window.addEventListener("pageshow", function () {
      for (var i = 0; i < month.options.length; i++) if (month.options[i].defaultSelected) month.selectedIndex = i;
    });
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
    if (what === "show") {
      // A long list shows its first eight rows. This opens the rest in place and takes the button away.
      var list = document.getElementById(button.getAttribute("aria-controls"));
      if (!list) return;
      var first = list.querySelector(".more");
      list.classList.add("open");
      button.parentNode.hidden = true;
      if (first) { first.tabIndex = -1; first.focus({ preventScroll: true }); }
    }
    if (what === "copy") {
      var page = document.getElementById("page-text");
      if (page) copy(page.textContent, button);
    }
  });
})();
