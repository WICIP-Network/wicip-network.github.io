import { HtmlBasePlugin } from "@11ty/eleventy";
import markdownIt from "markdown-it";

const md = markdownIt({ html: true });

export default function (eleventyConfig) {
  // Changes on every build, so browsers fetch the newest stylesheet after an update.
  eleventyConfig.addGlobalData("buildId", () => Date.now().toString(36));
  // Build date, used to tell past meetings from upcoming ones.
  eleventyConfig.addGlobalData("today", () => new Date().toISOString().slice(0, 10));

  // Until the wicipnetwork.org domain is connected, GitHub serves the site from
  // a sub-folder (/wicip-network/). The deploy workflow sets PATH_PREFIX for that,
  // and this plugin rewrites every root link ("/sessions/") to match.
  eleventyConfig.addPlugin(HtmlBasePlugin);

  eleventyConfig.addPassthroughCopy("src/assets");
  eleventyConfig.addPassthroughCopy({ "src/favicon.svg": "favicon.svg" });
  eleventyConfig.addPassthroughCopy("src/CNAME");

  // Highlights a menu group when the current page is one of its children.
  eleventyConfig.addFilter("containsUrl", (items, url) => items.some((item) => item.url === url));
  eleventyConfig.addFilter("md", (text) => md.renderInline(String(text || "")));
  // *Journal Name* in a takeaway becomes italic; everything else is escaped.
  eleventyConfig.addFilter("italics", (text) =>
    String(text).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]).replace(/\*([^*]+)\*/g, "<em>$1</em>"));
  // Distinct values of one field across a list, e.g. every interest members listed.
  eleventyConfig.addFilter("uniqueValues", (items, key) =>
    [...new Set(items.flatMap((i) => [].concat(i[key] || [])).filter(Boolean))].sort((a, b) => a.localeCompare(b)));
  eleventyConfig.addFilter("where", (items, key, value) => items.filter((i) => [].concat(i[key] || []).includes(value)));
  // "2027-01-20" -> "January 20, 2027"
  eleventyConfig.addFilter("longDate", (iso) =>
    new Date(iso + "T12:00:00Z").toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" }));
  eleventyConfig.addShortcode("year", () => String(new Date().getFullYear()));

  // Links that leave the site, and PDFs, open in a new tab.
  eleventyConfig.addTransform("external-links", function (content) {
    if (!(this.page.outputPath || "").endsWith(".html")) return content;
    return content.replace(/<a\b[^>]*\bhref="((?:https?:\/\/|\/)[^"]+)"[^>]*>/g, (tag, url) => {
      const isPdf = /\.pdf(?:[?#].*)?$/i.test(url);
      const isExternal = /^https?:\/\//.test(url) && !/^https?:\/\/(www\.)?wicipnetwork\.org/.test(url);
      if ((!isPdf && !isExternal) || /\btarget=/.test(tag)) return tag;
      const withRel = /\brel="/.test(tag)
        ? tag.replace(/\brel="([^"]*)"/, (rel, value) => `rel="${/noopener/.test(value) ? value : value + " noopener"}"`)
        : tag.replace(/>$/, ' rel="noopener">');
      return withRel.replace(/>$/, ' target="_blank">');
    });
  });

  return {
    pathPrefix: process.env.PATH_PREFIX || "/",
    dir: { input: "src", output: "_site", includes: "_includes", data: "_data" },
    markdownTemplateEngine: "njk",
    htmlTemplateEngine: "njk",
  };
}
