import { useState } from 'react'
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import LandingPage from './components/LandingPage'
import ResearchPage from './components/ResearchPage'

function App() {
    return (
        <Router>
            <div className="min-h-screen bg-[#212842] text-[#FFFFFF] font-ibm-plex-serif selection:bg-[#FFFFFF] selection:text-[#212842]">
                <Routes>
                    <Route path="/" element={<LandingPage />} />
                    <Route path="/research" element={<ResearchPage />} />
                </Routes>
            </div>
        </Router>
    )
}

export default App
