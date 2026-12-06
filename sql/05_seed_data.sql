-- Couch Potato development seed. Select an initialized database before running.
-- Run one import at a time with foreign-key checks enabled.
-- Movie-platform availability is illustrative demo data and is not verified live.
-- Runtimes represent selected releases and can differ across editions.

SET @couch_seed_movies = '[
  {"industry":"Hollywood","title":"The Dark Knight","year":2008,"runtime":152,"synopsis":"A masked vigilante and a district attorney struggle to protect Gotham from a criminal who turns public fear into a weapon.","genres":["Action","Crime","Thriller"],"platform":"Netflix"},
  {"industry":"Hollywood","title":"Inception","year":2010,"runtime":148,"synopsis":"A team that enters dreams attempts to plant an idea deep inside the mind of an heir.","genres":["Action","Science Fiction","Thriller"],"platform":"Prime Video"},
  {"industry":"Hollywood","title":"Interstellar","year":2014,"runtime":169,"synopsis":"A former pilot leaves his family to search for a habitable world as crops fail on Earth.","genres":["Adventure","Drama","Science Fiction"],"platform":"JioHotstar"},
  {"industry":"Hollywood","title":"Jurassic Park","year":1993,"runtime":127,"synopsis":"A preview of a dinosaur theme park turns into a struggle for survival when its safeguards fail.","genres":["Adventure","Science Fiction","Thriller"],"platform":"ZEE5"},
  {"industry":"Hollywood","title":"The Lion King","year":1994,"runtime":88,"synopsis":"A young lion driven from home must decide whether to return and challenge the uncle who took power.","genres":["Adventure","Animation","Drama"]},
  {"industry":"Hollywood","title":"Toy Story","year":1995,"runtime":81,"synopsis":"A cowboy toy fears losing his place when a confident space ranger joins the playroom.","genres":["Adventure","Animation","Comedy"]},
  {"industry":"Hollywood","title":"The Sixth Sense","year":1999,"runtime":107,"synopsis":"A child psychologist works with a frightened boy who sees people no one else can see.","genres":["Drama","Horror","Mystery"]},
  {"industry":"Hollywood","title":"La La Land","year":2016,"runtime":128,"synopsis":"An aspiring actor and a jazz pianist fall in love while chasing careers that pull them in different directions.","genres":["Drama","Musical","Romance"]},
  {"industry":"Bollywood","title":"3 Idiots","year":2009,"runtime":170,"synopsis":"Two former engineering students search for a missing friend and recall how he challenged their college''s rules.","genres":["Comedy","Drama"],"platform":"SonyLIV"},
  {"industry":"Bollywood","title":"Dangal","year":2016,"runtime":161,"synopsis":"A former wrestler coaches his daughters toward competition despite resistance in their village.","genres":["Drama"],"platform":"Sun NXT"},
  {"industry":"Bollywood","title":"Lagaan","year":2001,"runtime":224,"synopsis":"Villagers in colonial India wager their tax bill on a cricket match against British officers.","genres":["Drama","Musical"],"platform":"Netflix"},
  {"industry":"Bollywood","title":"Dilwale Dulhania Le Jayenge","year":1995,"runtime":189,"synopsis":"Two young travellers fall in love, and one follows the other to India to win over her family.","genres":["Drama","Musical","Romance"],"platform":"Prime Video"},
  {"industry":"Bollywood","title":"Andhadhun","year":2018,"runtime":139,"synopsis":"A pianist pretending to be blind stumbles into a murder and must keep up the act to survive.","genres":["Crime","Mystery","Thriller"]},
  {"industry":"Bollywood","title":"Kahaani","year":2012,"runtime":122,"synopsis":"A pregnant woman searching for her husband in Kolkata uncovers a trail that others want erased.","genres":["Mystery","Thriller"]},
  {"industry":"Bollywood","title":"Stree","year":2018,"runtime":128,"synopsis":"A tailor and his friends investigate a legend that keeps the men of their town indoors at night.","genres":["Comedy","Horror","Mystery"]},
  {"industry":"Bollywood","title":"Zindagi Na Milegi Dobara","year":2011,"runtime":155,"synopsis":"Three friends travel across Spain and take turns choosing challenges that force them to face their fears.","genres":["Adventure","Comedy","Drama"]},
  {"industry":"Kannada","title":"Lucia","year":2013,"runtime":135,"synopsis":"A cinema usher takes a pill that gives him vivid dreams of stardom, and the boundaries between his lives start to blur.","genres":["Drama","Science Fiction","Thriller"],"platform":"JioHotstar"},
  {"industry":"Kannada","title":"U Turn","year":2016,"runtime":121,"synopsis":"A reporter investigating illegal turns on a flyover discovers a string of deaths connected to her story.","genres":["Horror","Mystery","Thriller"],"platform":"ZEE5"},
  {"industry":"Kannada","title":"Kirik Party","year":2016,"runtime":165,"synopsis":"A mischievous engineering student navigates friendship, grief, and first love over his college years.","genres":["Comedy","Drama","Romance"],"platform":"SonyLIV"},
  {"industry":"Kannada","title":"Godhi Banna Sadharana Mykattu","year":2016,"runtime":144,"synopsis":"A busy son searches for his missing father and confronts how little time he has spent getting to know him.","genres":["Drama","Thriller"],"platform":"Sun NXT"},
  {"industry":"Kannada","title":"Dia","year":2020,"runtime":138,"synopsis":"A reserved student reconnects with an old love before a sudden loss reshapes her future.","genres":["Drama","Romance"]},
  {"industry":"Kannada","title":"Love Mocktail","year":2020,"runtime":147,"synopsis":"A chance encounter prompts a man to recount the relationships that shaped his search for love.","genres":["Drama","Romance"]},
  {"industry":"Kannada","title":"777 Charlie","year":2022,"runtime":164,"synopsis":"A stray Labrador disrupts a solitary factory worker''s routine and draws him into a road trip.","genres":["Adventure","Drama"]},
  {"industry":"Kannada","title":"Kantara","year":2022,"runtime":148,"synopsis":"A village champion is drawn into a land dispute rooted in old promises and local ritual.","genres":["Action","Drama","Fantasy"]},
  {"industry":"Tamil","title":"Vikram","year":2022,"runtime":175,"synopsis":"An investigator tracing a series of masked killings uncovers a secret tied to a missing shipment.","genres":["Action","Crime","Thriller"],"platform":"Netflix"},
  {"industry":"Tamil","title":"Kaithi","year":2019,"runtime":145,"synopsis":"A newly released prisoner must drive injured officers to safety before he can meet his daughter.","genres":["Action","Crime","Thriller"],"platform":"Prime Video"},
  {"industry":"Tamil","title":"Jigarthanda","year":2014,"runtime":171,"synopsis":"A filmmaker researches a feared gangster and soon finds the man taking control of the production.","genres":["Comedy","Crime","Thriller"],"platform":"JioHotstar"},
  {"industry":"Tamil","title":"96","year":2018,"runtime":158,"synopsis":"A school reunion gives a photographer and his childhood sweetheart one night to talk about their past.","genres":["Drama","Romance"],"platform":"ZEE5"},
  {"industry":"Tamil","title":"Super Deluxe","year":2019,"runtime":176,"synopsis":"A series of bad decisions entangles several families over an eventful day in Chennai.","genres":["Comedy","Crime","Drama"]},
  {"industry":"Tamil","title":"Ratsasan","year":2018,"runtime":170,"synopsis":"A would-be filmmaker turned police officer pursues a killer targeting schoolgirls.","genres":["Crime","Mystery","Thriller"]},
  {"industry":"Tamil","title":"Enthiran","year":2010,"runtime":177,"synopsis":"A scientist builds a humanlike robot whose emerging emotions make it increasingly difficult to control.","genres":["Action","Science Fiction"]},
  {"industry":"Tamil","title":"Anbe Sivam","year":2003,"runtime":160,"synopsis":"Two strangers stranded by bad weather travel together and argue about what gives life meaning.","genres":["Adventure","Comedy","Drama"]},
  {"industry":"Telugu","title":"Eega","year":2012,"runtime":145,"synopsis":"A murdered man returns as a housefly and uses his tiny size to outwit the person who killed him.","genres":["Action","Comedy","Fantasy"],"platform":"SonyLIV"},
  {"industry":"Telugu","title":"Mahanati","year":2018,"runtime":177,"synopsis":"A young reporter pieces together the rise and private struggles of celebrated actor Savitri.","genres":["Drama"],"platform":"Sun NXT"},
  {"industry":"Telugu","title":"Jersey","year":2019,"runtime":157,"synopsis":"A former cricketer returns to the sport in his thirties after a promise to his son pushes him to try again.","genres":["Drama"],"platform":"Netflix"},
  {"industry":"Telugu","title":"RRR","year":2022,"runtime":182,"synopsis":"Two men become close friends in colonial India while keeping their opposing missions secret.","genres":["Action","Adventure","Drama"],"platform":"Prime Video"},
  {"industry":"Telugu","title":"Baahubali: The Beginning","year":2015,"runtime":159,"synopsis":"A climber reaches the world above his village and learns that his origins are tied to a kingdom at war.","genres":["Action","Adventure","Fantasy"]},
  {"industry":"Telugu","title":"Baahubali 2: The Conclusion","year":2017,"runtime":167,"synopsis":"A young heir learns how his father lost the throne before returning to challenge the ruler who took it.","genres":["Action","Adventure","Fantasy"]},
  {"industry":"Telugu","title":"Pelli Choopulu","year":2016,"runtime":125,"synopsis":"An awkward matchmaking visit brings together an aspiring chef and a business-minded woman who decide to run a food truck.","genres":["Comedy","Romance"]},
  {"industry":"Telugu","title":"Agent Sai Srinivasa Athreya","year":2019,"runtime":148,"synopsis":"A small-town private detective investigating an unidentified body becomes a suspect in a larger case.","genres":["Comedy","Crime","Mystery"]}
]';

START TRANSACTION;

INSERT INTO genres (name)
SELECT seed.name
FROM (VALUES
    ROW('Action'),
    ROW('Adventure'),
    ROW('Animation'),
    ROW('Comedy'),
    ROW('Crime'),
    ROW('Drama'),
    ROW('Fantasy'),
    ROW('Horror'),
    ROW('Musical'),
    ROW('Mystery'),
    ROW('Romance'),
    ROW('Science Fiction'),
    ROW('Thriller')
) AS seed(name)
LEFT JOIN genres AS existing ON existing.name = CONVERT(seed.name USING utf8mb4) COLLATE utf8mb4_0900_ai_ci
WHERE existing.id IS NULL;

INSERT INTO platforms (name)
SELECT seed.name
FROM (VALUES
    ROW('Netflix'),
    ROW('Prime Video'),
    ROW('JioHotstar'),
    ROW('ZEE5'),
    ROW('SonyLIV'),
    ROW('Sun NXT')
) AS seed(name)
LEFT JOIN platforms AS existing ON existing.name = CONVERT(seed.name USING utf8mb4) COLLATE utf8mb4_0900_ai_ci
WHERE existing.id IS NULL;

-- Title and release year identify a seed entry. Preserve existing catalogue metadata.
INSERT INTO movies (title, release_year, runtime_minutes, synopsis, tmdb_id, poster_url)
SELECT seed.title, seed.release_year, seed.runtime_minutes, seed.synopsis, NULL, NULL
FROM JSON_TABLE(@couch_seed_movies, '$[*]' COLUMNS (
    title VARCHAR(255) PATH '$.title',
    release_year SMALLINT UNSIGNED PATH '$.year',
    runtime_minutes SMALLINT UNSIGNED PATH '$.runtime',
    synopsis VARCHAR(500) PATH '$.synopsis'
)) AS seed
LEFT JOIN movies AS movie
    ON movie.title = CONVERT(seed.title USING utf8mb4) COLLATE utf8mb4_0900_ai_ci
    AND movie.release_year = seed.release_year
WHERE movie.id IS NULL;

INSERT INTO movie_genres (movie_id, genre_id)
SELECT movie.id, genre.id
FROM JSON_TABLE(@couch_seed_movies, '$[*]' COLUMNS (
    title VARCHAR(255) PATH '$.title',
    release_year SMALLINT UNSIGNED PATH '$.year',
    NESTED PATH '$.genres[*]' COLUMNS (genre_name VARCHAR(60) PATH '$')
)) AS seed
-- Only link title/year pairs that identify exactly one existing movie.
-- If a local catalogue has an ambiguous pair, leave its movies unlinked by this seed.
JOIN (
    SELECT title, release_year, MIN(id) AS id
    FROM movies
    GROUP BY title, release_year
    HAVING COUNT(*) = 1
) AS movie
    ON movie.title = CONVERT(seed.title USING utf8mb4) COLLATE utf8mb4_0900_ai_ci
    AND movie.release_year = seed.release_year
JOIN genres AS genre ON genre.name = CONVERT(seed.genre_name USING utf8mb4) COLLATE utf8mb4_0900_ai_ci
LEFT JOIN movie_genres AS existing
    ON existing.movie_id = movie.id AND existing.genre_id = genre.id
WHERE existing.movie_id IS NULL;

-- Demo links carry no watch URLs and make no claim about actual availability.
INSERT INTO movie_platforms (movie_id, platform_id, watch_url)
SELECT movie.id, platform.id, NULL
FROM JSON_TABLE(@couch_seed_movies, '$[*]' COLUMNS (
    title VARCHAR(255) PATH '$.title',
    release_year SMALLINT UNSIGNED PATH '$.year',
    platform_name VARCHAR(100) PATH '$.platform'
)) AS seed
-- Only link title/year pairs that identify exactly one existing movie.
-- If a local catalogue has an ambiguous pair, leave its movies unlinked by this seed.
JOIN (
    SELECT title, release_year, MIN(id) AS id
    FROM movies
    GROUP BY title, release_year
    HAVING COUNT(*) = 1
) AS movie
    ON movie.title = CONVERT(seed.title USING utf8mb4) COLLATE utf8mb4_0900_ai_ci
    AND movie.release_year = seed.release_year
JOIN platforms AS platform ON platform.name = CONVERT(seed.platform_name USING utf8mb4) COLLATE utf8mb4_0900_ai_ci
LEFT JOIN movie_platforms AS existing
    ON existing.movie_id = movie.id AND existing.platform_id = platform.id
WHERE existing.movie_id IS NULL;

COMMIT;

SET @couch_seed_movies = NULL;
