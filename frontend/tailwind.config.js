/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                background: "hsl(var(--background))",
                foreground: "hsl(var(--foreground))",
                primary: {
                    DEFAULT: "#212842", // Midnight Indigo
                    foreground: "#FFFFFF", // White
                },
                secondary: {
                    DEFAULT: "#FFFFFF",
                    foreground: "#212842",
                },
                muted: {
                    DEFAULT: "hsl(var(--muted))",
                    foreground: "hsl(var(--muted-foreground))",
                },
                accent: {
                    DEFAULT: "hsl(var(--accent))",
                    foreground: "hsl(var(--accent-foreground))",
                },
                border: "hsl(var(--border))",
            },
            fontFamily: {
                sans: ["Inter", "sans-serif"],
                serif: ["Merriweather", "serif"],
                anton: ["Anton", "sans-serif"],
                "space-mono": ["Space Mono", "monospace"],
                poppins: ["Poppins", "sans-serif"],
                "eb-garamond": ["EB Garamond", "serif"],
                "ibm-plex-serif": ["IBM Plex Serif", "serif"],
            },
        },
    },
    plugins: [],
}
