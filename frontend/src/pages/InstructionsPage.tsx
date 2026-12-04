import { Link } from "react-router-dom";
import badge from "../assets/sight-seeking-badge.png";

export default function InstructionsPage() {
  return (
    <div className="about text-page instructions-page">
      <img src={badge} alt="Sight Seeking badge" className="about-badge" />
      <h1>Instructions</h1>
      <p>
        Everything you can do on Sight Seeking, and how to do it. Browsing is
        open to everyone; reporting and managing sightings needs a free account.
      </p>

      <nav className="instructions-toc" aria-label="On this page">
        <a href="#navigation">Navigation</a>
        <a href="#account">Your account</a>
        <a href="#report">Reporting a sighting</a>
        <a href="#explore">Exploring sightings</a>
        <a href="#species">Species pages</a>
        <a href="#finder">Finder</a>
        <a href="#hunting">Hunting seasons</a>
        <a href="#stats">Statistics</a>
        <a href="#manage">Managing your sightings</a>
      </nav>

      <section id="navigation">
        <h2>Navigation</h2>
        <p>
          Use the menu bar at the top of every page. The page you are on is
          underlined in gold. On a phone or small window, tap ☰ to open the
          menu. Click the Sight Seeking name to return to the home page.
        </p>
        <dl className="instructions-list">
          <dt><Link to="/sightings">Explore</Link></dt>
          <dd>Search and filter every public sighting on a map or as a list.</dd>
          <dt><Link to="/species">Species</Link></dt>
          <dd>A field guide to the species of San Diego County.</dd>
          <dt><Link to="/finder">Finder</Link></dt>
          <dd>See what has been spotted in a region, and when.</dd>
          <dt><Link to="/hunting-seasons">Hunting Seasons</Link></dt>
          <dd>Approximate seasons for game species, and which are open today.</dd>
          <dt><Link to="/stats">Stats</Link></dt>
          <dd>Charts of community activity.</dd>
          <dt><Link to="/blog">Blog</Link>, <Link to="/about">About Us</Link>, <Link to="/links">Links</Link></dt>
          <dd>Posts from the team, who we are, and our project documents.</dd>
          <dt>Report a Sighting</dt>
          <dd>The gold button: share something you saw.</dd>
        </dl>
      </section>

      <section id="account">
        <h2>Your account</h2>
        <p>
          Choose <Link to="/signup">Sign Up</Link> to create an account, or{" "}
          <Link to="/login">Log In</Link> if you already have one. Once you are
          logged in, the menu shows your name, a <strong>My Sightings</strong>{" "}
          link, and a <strong>Log Out</strong> button.
        </p>
      </section>

      <section id="report">
        <h2>Reporting a sighting</h2>
        <ol className="instructions-steps">
          <li>Click <strong>Report a Sighting</strong> in the menu (log in first if asked).</li>
          <li>
            <strong>Allow location access</strong> when your browser asks. Sight
            Seeking fills in your latitude and longitude automatically and shows
            how accurate the reading is. If you were somewhere else, click the
            map or drag the pin to the right spot, or type the coordinates. The
            region the spot belongs to appears under the map.
          </li>
          <li>Choose the <strong>species</strong>. The date and time start at "now"; change them if you saw it earlier.</li>
          <li>Enter <strong>how many</strong> you saw and, if you noticed, what they were <strong>doing</strong> (feeding, resting, hunting…).</li>
          <li>Add any <strong>notes</strong>, then press <strong>Submit Sighting</strong>.</li>
        </ol>
        <p>
          If location detection doesn't work, check that location access is
          allowed for this site in your browser settings, then press{" "}
          <strong>Use my current location</strong> to try again. Tip: the{" "}
          <strong>Report a sighting</strong> button on a species page fills in
          that species for you.
        </p>
      </section>

      <section id="explore">
        <h2>Exploring sightings</h2>
        <p>
          On the <Link to="/sightings">Explore</Link> page, narrow the results
          with any combination of filters:
        </p>
        <ul className="instructions-bullets">
          <li><strong>Search</strong>: words in the species name, scientific name, notes or region.</li>
          <li><strong>Category</strong> and <strong>Species</strong>: choosing a category shortens the species list.</li>
          <li><strong>Region</strong>: one of 18 areas, from the coast to the desert.</li>
          <li><strong>Behavior</strong>: what the animals were doing.</li>
          <li><strong>From</strong> / <strong>To</strong>: a date range (both days included).</li>
        </ul>
        <p>
          Switch between <strong>Map</strong> and <strong>List</strong> at the
          top right. On the map, numbered green circles are groups of nearby
          sightings: click one (or zoom in) to split it apart, then click a pin
          for details. <strong>Clear filters</strong> resets everything. Filters
          are saved in the page address, so you can bookmark or share a search.
        </p>
      </section>

      <section id="species">
        <h2>Species pages</h2>
        <p>
          The <Link to="/species">Species</Link> page lists every species with a
          photo. Search by name, filter by category, or sort by most sightings.
          Click a species to see its description and conservation status, a map
          of where it has been seen, sightings by month, its top regions and
          behaviors, hunting seasons (for game species), and recent sightings.
          Species names on sighting cards and map pins also link here.
        </p>
      </section>

      <section id="finder">
        <h2>Finder</h2>
        <p>
          Planning a trip? On the <Link to="/finder">Finder</Link> page, choose a
          region, or press <strong>Use my location</strong>, to see every
          species reported there, most common first. Pick a month to see what
          people have spotted at that time of year.
        </p>
      </section>

      <section id="hunting">
        <h2>Hunting seasons</h2>
        <p>
          The <Link to="/hunting-seasons">Hunting Seasons</Link> page lists
          approximate seasons for each game species with how many days until
          each opens or closes. Tick <strong>Open today only</strong> to see
          what is in season. Dates are for reference only; always confirm with
          the California Department of Fish and Wildlife.
        </p>
      </section>

      <section id="stats">
        <h2>Statistics</h2>
        <p>
          The <Link to="/stats">Stats</Link> page shows totals, sightings per
          month for the past year, the most spotted species, activity in each
          region, and recorded behaviors. Hover over (or tab to) a bar for
          exact numbers, open <strong>Show as table</strong> to read the
          values, and click a species, region or behavior to explore those
          sightings.
        </p>
      </section>

      <section id="manage">
        <h2>Managing your sightings</h2>
        <p>
          <Link to="/my-sightings">My Sightings</Link> lists everything you have
          reported and shows whether each one is public or private. From there
          you can edit or delete any of your sightings.
        </p>
      </section>
    </div>
  );
}
