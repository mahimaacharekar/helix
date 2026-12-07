import { ArrowRight } from 'lucide-react'
import TextType from './TextType'
import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'

const LandingPage = () => {
    const navigate = useNavigate()

    return (
        <div className="relative min-h-screen flex flex-col items-center justify-center overflow-hidden bg-black text-white">
            {/* Background Image: Ensure you place your image as 'bg-landing.jpg' in the public folder */}
            <div
                className="absolute inset-0 z-0 bg-cover bg-center opacity-[0.85]"
                style={{ backgroundImage: "url('/bg-landing.png')" }}
            />

            {/* Content */}
            <div className="relative z-20 flex flex-col items-center text-center px-4">

                {/* Main Title: Parallax */}
                <motion.h1
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.8, ease: "easeOut" }}
                    className="text-6xl md:text-[8rem] font-bold tracking-wider mb-6 drop-shadow-2xl uppercase leading-none"
                    style={{ fontFamily: "'Anton', sans-serif" }}
                >
                    Parallax
                </motion.h1>

                {/* Punchline */}
                <div className="flex items-center justify-center mb-10 w-full px-4 text-center">
                    <TextType
                        text={[
                            "Insights Across Research Papers"
                        ]}
                        typingSpeed={50}
                        deletingSpeed={30}
                        pauseDuration={2000}
                        loop={false}
                        className="text-2xl md:text-3xl font-space-mono tracking-tighter opacity-80 inline-block"
                        cursorCharacter="_"
                    />
                </div>

                {/* Call to Action */}
                <motion.button
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                    transition={{ delay: 0.6, duration: 0.4 }}
                    onClick={() => navigate('/research')}
                    className="group flex items-center gap-3 px-10 py-5 bg-white/90 backdrop-blur-md border border-white/20 text-black rounded-full font-space-mono font-bold text-xl hover:bg-white transition-all shadow-[0_0_30px_rgba(255,255,255,0.4)] hover:shadow-[0_0_60px_rgba(255,255,255,0.8)]"
                >
                    Initialize Engine
                    <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </motion.button>

                {/* Footer Technical Badge */}
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 0.6 }}
                    transition={{ delay: 1.0, duration: 1.0 }}
                    className="mt-24 text-sm font-mono tracking-widest uppercase opacity-60"
                >
                    System v1.0 • Agentic Research Core
                </motion.div>
            </div>
        </div>
    )
}

export default LandingPage
