// Fullscreen, swipeable photo viewer for any `.pswp-gallery` on a page that sets
// `images: photoswipe: true` in its front matter (the theme loads this file and
// PhotoSwipe's CSS for those pages). Each photo is an <a> pointing at a large
// image, with data-pswp-width / data-pswp-height; a <figcaption> inside it is
// shown under the photo. The viewer's own code loads only on the first tap.
import PhotoSwipeLightbox from "https://cdn.jsdelivr.net/npm/photoswipe@5.4.4/dist/photoswipe-lightbox.esm.min.js";

const lightbox = new PhotoSwipeLightbox({
  gallery: ".pswp-gallery",
  children: "a",
  pswpModule: () => import("https://cdn.jsdelivr.net/npm/photoswipe@5.4.4/dist/photoswipe.esm.min.js"),
  bgOpacity: 1, // solid backdrop: the page never shows through behind a photo
});

lightbox.on("uiRegister", () => {
  lightbox.pswp.ui.registerElement({
    name: "caption",
    order: 9,
    isButton: false,
    appendTo: "root",
    onInit: (el, pswp) => {
      pswp.on("change", () => {
        const item = pswp.currSlide.data.element;
        const caption = item && item.querySelector("figcaption");
        el.textContent = caption ? caption.textContent.trim() : "";
      });
    },
  });
});

lightbox.init();
