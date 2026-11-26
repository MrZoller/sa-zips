// SA Zips. The only script on the site, and none of it comes from anyone else.
// It makes the month picker and the zip box go to a page. Without it the page
// still reads the same; only those two controls do nothing.
(function () {
  var form = document.querySelector("form.controls");
  if (!form) return;
  var month = form.querySelector("select");
  var zip = form.querySelector("input");
  month.addEventListener("change", function () { window.location.href = month.value; });
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var value = zip.value.trim();
    if (/^[0-9]{5}$/.test(value)) window.location.href = form.dataset.root + value + "/" + form.dataset.month;
  });
})();
