// SA Zips. The only script on the site, and none of it comes from anyone else.
// It makes the month picker and the zip box go to a page, answers a zip that has
// no brief, runs the share, print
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
    // A zip with no brief is answered in place, under the box. The page says which zips have a brief, which have
    // offenses on file and no brief, and which have only calls. Any other zip has nothing on file. A page that was
    // not told which zips have calls sends the rest on, and a zip with no brief then meets the not-found page.
    var answer = document.querySelector(".zip-answer");
    var among = function (list, value) { return (" " + list + " ").indexOf(" " + value + " ") >= 0; };
    var why = function (value) {
      var known = form.dataset;
      if (!answer || known.briefs === undefined || among(known.briefs, value)) return null;
      if (among(known.offenses, value)) return "no-map";
      if (known.calls === undefined) return null;
      return among(known.calls, value) ? "calls-only" : "nothing";
    };
    zip.addEventListener("input", function () { if (answer) answer.hidden = true; });
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var value = zip.value.trim();
      if (!/^[0-9]{5}$/.test(value)) return;
      var reason = why(value);
      var said = reason && document.getElementById("zip-" + reason);
      if (!said) { window.location.href = form.dataset.root + value + "/" + form.dataset.month; return; }
      var words = said.content.cloneNode(true);
      var typed = words.querySelectorAll(".typed");
      for (var i = 0; i < typed.length; i++) typed[i].textContent = value;      // five digits, checked above
      answer.textContent = "";
      answer.appendChild(words);
      answer.hidden = false;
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
