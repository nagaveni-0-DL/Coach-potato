document.querySelectorAll("[data-movie-poster]").forEach((image) => {
    const showArtwork = () => {
        image.classList.toggle("is-ready", image.naturalWidth > 0);
    };
    image.addEventListener("load", showArtwork);
    image.addEventListener("error", showArtwork);
    if (image.complete) showArtwork();
});
