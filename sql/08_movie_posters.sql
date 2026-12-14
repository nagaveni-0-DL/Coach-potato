-- Couch Potato seed posters. Verified against TMDB on 2026-12-14.
-- Select and verify the target database before running. No schema changes.
-- Each source record is https://www.themoviedb.org/movie/{tmdb_id}.
-- The language fields record the film's original language and the artwork tag.
SET @couch_poster_manifest = '
[
    {"title":"The Dark Knight","release_year":2008,"language":"en","tmdb_id":155,"poster_url":"https://image.tmdb.org/t/p/w500/qJ2tW6WMUDux911r6m7haRef0WH.jpg","art_language":"en"},
    {"title":"Inception","release_year":2010,"language":"en","tmdb_id":27205,"poster_url":"https://image.tmdb.org/t/p/w500/ljsZTbVsrQSqZgWeep2B1QiDKuh.jpg","art_language":"en"},
    {"title":"Interstellar","release_year":2014,"language":"en","tmdb_id":157336,"poster_url":"https://image.tmdb.org/t/p/w500/yQvGrMoipbRoddT0ZR8tPoR7NfX.jpg","art_language":"en"},
    {"title":"Jurassic Park","release_year":1993,"language":"en","tmdb_id":329,"poster_url":"https://image.tmdb.org/t/p/w500/oU7Oq2kFAAlGqbU4VoAE36g4hoI.jpg","art_language":"en"},
    {"title":"The Lion King","release_year":1994,"language":"en","tmdb_id":8587,"poster_url":"https://image.tmdb.org/t/p/w500/sKCr78MXSLixwmZ8DyJLrpMsd15.jpg","art_language":"en"},
    {"title":"Toy Story","release_year":1995,"language":"en","tmdb_id":862,"poster_url":"https://image.tmdb.org/t/p/w500/uXDfjJbdP4ijW5hWSBrPrlKpxab.jpg","art_language":"en"},
    {"title":"The Sixth Sense","release_year":1999,"language":"en","tmdb_id":745,"poster_url":"https://image.tmdb.org/t/p/w500/vOyfUXNFSnaTk7Vk5AjpsKTUWsu.jpg","art_language":"en"},
    {"title":"La La Land","release_year":2016,"language":"en","tmdb_id":313369,"poster_url":"https://image.tmdb.org/t/p/w500/uDO8zWDhfWwoFdKS4fzkUJt0Rf0.jpg","art_language":"en"},
    {"title":"3 Idiots","release_year":2009,"language":"hi","tmdb_id":20453,"poster_url":"https://image.tmdb.org/t/p/w500/gmSRHU1Wtiatj8KoyVt8rT9ockx.jpg","art_language":"hi"},
    {"title":"Dangal","release_year":2016,"language":"hi","tmdb_id":360814,"poster_url":"https://image.tmdb.org/t/p/w500/cJRPOLEexI7qp2DKtFfCh7YaaUG.jpg","art_language":"hi"},
    {"title":"Lagaan","release_year":2001,"language":"hi","tmdb_id":19666,"poster_url":"https://image.tmdb.org/t/p/w500/z82yWJJ6MJzBjGMfioNcs3KnY5U.jpg","art_language":"hi"},
    {"title":"Dilwale Dulhania Le Jayenge","release_year":1995,"language":"hi","tmdb_id":19404,"poster_url":"https://image.tmdb.org/t/p/w500/2CAL2433ZeIihfX1Hb2139CX0pW.jpg","art_language":"hi"},
    {"title":"Andhadhun","release_year":2018,"language":"hi","tmdb_id":534780,"poster_url":"https://image.tmdb.org/t/p/w500/dy3K6hNvwE05siGgiLJcEiwgpdO.jpg","art_language":"hi"},
    {"title":"Kahaani","release_year":2012,"language":"hi","tmdb_id":82825,"poster_url":"https://image.tmdb.org/t/p/w500/eJpl0LdFTSA3wcPYtUUgbsBxPbe.jpg","art_language":"en"},
    {"title":"Stree","release_year":2018,"language":"hi","tmdb_id":533991,"poster_url":"https://image.tmdb.org/t/p/w500/2xLDWr72Wxc1JGmbxza2V8g26YH.jpg","art_language":"hi"},
    {"title":"Zindagi Na Milegi Dobara","release_year":2011,"language":"hi","tmdb_id":61202,"poster_url":"https://image.tmdb.org/t/p/w500/hKO9O715wYxjkQSEv47giCYcyO8.jpg","art_language":"hi"},
    {"title":"Lucia","release_year":2013,"language":"kn","tmdb_id":219343,"poster_url":"https://image.tmdb.org/t/p/w500/svn981N5s5OUuaBnXwXvteXnhXY.jpg","art_language":"kn"},
    {"title":"U Turn","release_year":2016,"language":"kn","tmdb_id":397490,"poster_url":"https://image.tmdb.org/t/p/w500/fjl9czd3zj0QpeaXAysAGwM9UrD.jpg","art_language":"en"},
    {"title":"Kirik Party","release_year":2016,"language":"kn","tmdb_id":433327,"poster_url":"https://image.tmdb.org/t/p/w500/16gpI8K51r2FzZ9wE0VXmrG5v9c.jpg","art_language":"kn"},
    {"title":"Godhi Banna Sadharana Mykattu","release_year":2016,"language":"kn","tmdb_id":402109,"poster_url":"https://image.tmdb.org/t/p/w500/4dImTMse7PPFGHPG6GQuwDng9fB.jpg","art_language":null},
    {"title":"Dia","release_year":2020,"language":"kn","tmdb_id":672128,"poster_url":"https://image.tmdb.org/t/p/w500/aLGHAdEW9iliiIOtWoUxqxyHtiB.jpg","art_language":"kn"},
    {"title":"Love Mocktail","release_year":2020,"language":"kn","tmdb_id":672125,"poster_url":"https://image.tmdb.org/t/p/w500/2zZHKvynaGFYxzqqWXoKXP3M1WH.jpg","art_language":"kn"},
    {"title":"777 Charlie","release_year":2022,"language":"kn","tmdb_id":634120,"poster_url":"https://image.tmdb.org/t/p/w500/hQh7xrfudzFNpyi3O9LETWIRj15.jpg","art_language":"kn"},
    {"title":"Kantara","release_year":2022,"language":"kn","tmdb_id":858485,"poster_url":"https://image.tmdb.org/t/p/w500/jIsKmkxMzdCZ0Ux1GVSnu8m6Na6.jpg","art_language":"kn"},
    {"title":"Vikram","release_year":2022,"language":"ta","tmdb_id":743563,"poster_url":"https://image.tmdb.org/t/p/w500/774UV1aCURb4s4JfEFg3IEMu5Zj.jpg","art_language":"ta"},
    {"title":"Kaithi","release_year":2019,"language":"ta","tmdb_id":587030,"poster_url":"https://image.tmdb.org/t/p/w500/hOF9CgPsy9aLr5GJEBESC8MEXFy.jpg","art_language":"ta"},
    {"title":"Jigarthanda","release_year":2014,"language":"ta","tmdb_id":270766,"poster_url":"https://image.tmdb.org/t/p/w500/dGhCQsveJQkzJsb2LOtDF1AHq31.jpg","art_language":"ta"},
    {"title":"96","release_year":2018,"language":"ta","tmdb_id":441717,"poster_url":"https://image.tmdb.org/t/p/w500/nrVloCa2hCFOztRF1DZU2jnWIiQ.jpg","art_language":"en"},
    {"title":"Super Deluxe","release_year":2019,"language":"ta","tmdb_id":432011,"poster_url":"https://image.tmdb.org/t/p/w500/rTsYDdFWyw87CTk4YgJO6nYmVcJ.jpg","art_language":"ta"},
    {"title":"Ratsasan","release_year":2018,"language":"ta","tmdb_id":412862,"poster_url":"https://image.tmdb.org/t/p/w500/mruUFlrVKiL994y3vvQBT8R2Vnf.jpg","art_language":"ta"},
    {"title":"Enthiran","release_year":2010,"language":"ta","tmdb_id":148284,"poster_url":"https://image.tmdb.org/t/p/w500/hai6CSCLxULO1RThjDP3lWAqOtQ.jpg","art_language":"ta"},
    {"title":"Anbe Sivam","release_year":2003,"language":"ta","tmdb_id":26910,"poster_url":"https://image.tmdb.org/t/p/w500/nT556HbikCCLABe8xQ4zQ2QIb0O.jpg","art_language":"ta"},
    {"title":"Eega","release_year":2012,"language":"te","tmdb_id":148265,"poster_url":"https://image.tmdb.org/t/p/w500/etHmdDnlfZv1dBilHhZ5zSuJnem.jpg","art_language":"te"},
    {"title":"Mahanati","release_year":2018,"language":"te","tmdb_id":459713,"poster_url":"https://image.tmdb.org/t/p/w500/5hwtlwoLdSpkoeusT0sf8qW5VFB.jpg","art_language":"te"},
    {"title":"Jersey","release_year":2019,"language":"te","tmdb_id":592898,"poster_url":"https://image.tmdb.org/t/p/w500/bU9q9yVtxeBiC0Do27CekHXNE6D.jpg","art_language":"te"},
    {"title":"RRR","release_year":2022,"language":"te","tmdb_id":579974,"poster_url":"https://image.tmdb.org/t/p/w500/82bRsKBE9qJAfkfqG0XeTIwoGuT.jpg","art_language":null},
    {"title":"Baahubali: The Beginning","release_year":2015,"language":"te","tmdb_id":256040,"poster_url":"https://image.tmdb.org/t/p/w500/jYnLA3fA05OZ6YVepV8qjnfu484.jpg","art_language":"te"},
    {"title":"Baahubali 2: The Conclusion","release_year":2017,"language":"te","tmdb_id":350312,"poster_url":"https://image.tmdb.org/t/p/w500/a0kH9TFooOFEGwBU2DiRuhzmHk6.jpg","art_language":null},
    {"title":"Pelli Choopulu","release_year":2016,"language":"te","tmdb_id":393841,"poster_url":"https://image.tmdb.org/t/p/w500/um5GCXgYAVwP46yzt9vD83MAXKd.jpg","art_language":"te"},
    {"title":"Agent Sai Srinivasa Athreya","release_year":2019,"language":"te","tmdb_id":610482,"poster_url":"https://image.tmdb.org/t/p/w500/jMVfhhWfHLawVp3kd55KBy3VBsW.jpg","art_language":"te"}
]';

START TRANSACTION;

UPDATE movies AS movie
JOIN JSON_TABLE(@couch_poster_manifest, '$[*]' COLUMNS (
    title        VARCHAR(255)    PATH '$.title',
    release_year SMALLINT        PATH '$.release_year',
    tmdb_id      INT UNSIGNED    PATH '$.tmdb_id',
    poster_url   VARCHAR(2048)   PATH '$.poster_url'
)) AS seed
    ON movie.release_year = seed.release_year
   AND CAST(movie.title AS BINARY) = CAST(seed.title AS BINARY)
LEFT JOIN movies AS duplicate_title
    ON duplicate_title.release_year = movie.release_year
   AND CAST(duplicate_title.title AS BINARY) = CAST(movie.title AS BINARY)
   AND duplicate_title.id <> movie.id
LEFT JOIN movies AS other_owner
    ON other_owner.tmdb_id = seed.tmdb_id
   AND other_owner.id <> movie.id
SET movie.tmdb_id = seed.tmdb_id,
    movie.poster_url = seed.poster_url
WHERE duplicate_title.id IS NULL
  AND other_owner.id IS NULL
  AND (movie.tmdb_id IS NULL OR movie.tmdb_id = seed.tmdb_id)
  AND (NULLIF(TRIM(movie.poster_url), '') IS NULL
       OR CAST(movie.poster_url AS BINARY) = CAST(seed.poster_url AS BINARY))
  AND (movie.tmdb_id IS NULL OR NULLIF(TRIM(movie.poster_url), '') IS NULL);

SELECT ROW_COUNT() AS poster_rows_updated;
COMMIT;

-- All 40 rows should report "verified" after import on a fresh seed catalogue.
-- Report existing conflicts and ambiguous or missing seed rows without changing them.
SELECT seed.title, seed.release_year, seed.original_language, seed.tmdb_id,
       CASE
           WHEN COUNT(movie.id) = 0 THEN 'missing seed row'
           WHEN COUNT(movie.id) > 1 THEN 'ambiguous title and year'
           WHEN MAX(movie.tmdb_id = seed.tmdb_id
                    AND CAST(movie.poster_url AS BINARY) = CAST(seed.poster_url AS BINARY)) = 1
               THEN 'verified'
           WHEN MAX(other_owner.id IS NOT NULL) = 1 THEN 'TMDB ID belongs to another movie'
           ELSE 'existing poster or TMDB ID preserved'
       END AS import_status
FROM JSON_TABLE(@couch_poster_manifest, '$[*]' COLUMNS (
    seed_order   FOR ORDINALITY,
    title        VARCHAR(255)    PATH '$.title',
    release_year SMALLINT        PATH '$.release_year',
    original_language CHAR(2)    PATH '$.language',
    tmdb_id      INT UNSIGNED    PATH '$.tmdb_id',
    poster_url   VARCHAR(2048)   PATH '$.poster_url'
)) AS seed
LEFT JOIN movies AS movie
    ON movie.release_year = seed.release_year
   AND CAST(movie.title AS BINARY) = CAST(seed.title AS BINARY)
LEFT JOIN movies AS other_owner
    ON other_owner.tmdb_id = seed.tmdb_id
   AND (movie.id IS NULL OR other_owner.id <> movie.id)
GROUP BY seed.seed_order, seed.title, seed.release_year, seed.original_language, seed.tmdb_id
ORDER BY seed.seed_order;

SET @couch_poster_manifest = NULL;
