import { useEffect, useRef, useState, useMemo, useCallback, createElement } from 'react';
import { gsap } from 'gsap';
import './TextType.css';

const TextType = ({
    text,
    as: Component = 'div',
    typingSpeed = 50,
    initialDelay = 0,
    pauseDuration = 2000,
    deletingSpeed = 30,
    loop = true,
    className = '',
    showCursor = true,
    hideCursorWhileTyping = false,
    cursorCharacter = '|',
    cursorClassName = '',
    cursorBlinkDuration = 0.5,
    textColors = [],
    variableSpeed,
    onSentenceComplete,
    startOnVisible = false,
    reverseMode = false,
    ...props
}) => {
    const [displayedText, setDisplayedText] = useState('');
    const [currentCharIndex, setCurrentCharIndex] = useState(0);
    const [isDeleting, setIsDeleting] = useState(false);
    const [currentTextIndex, setCurrentTextIndex] = useState(0);
    const [isVisible, setIsVisible] = useState(!startOnVisible);
    const cursorRef = useRef(null);
    const containerRef = useRef(null);

    const textArray = useMemo(() => {
        // Ensure text is always an array of strings
        if (typeof text === 'string') return [text];
        if (Array.isArray(text)) return text;
        return ['']; // Fallback
    }, [text]);

    const getRandomSpeed = useCallback(() => {
        if (!variableSpeed) return typingSpeed;
        const { min, max } = variableSpeed;
        return Math.random() * (max - min) + min;
    }, [variableSpeed, typingSpeed]);

    const getCurrentTextColor = () => {
        if (textColors.length === 0) return 'inherit';
        return textColors[currentTextIndex % textColors.length];
    };

    useEffect(() => {
        if (!startOnVisible) {
            setIsVisible(true);
            return;
        }

        if (!containerRef.current) return;

        const observer = new IntersectionObserver(
            entries => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        setIsVisible(true);
                    }
                });
            },
            { threshold: 0.1 }
        );

        observer.observe(containerRef.current);
        return () => observer.disconnect();
    }, [startOnVisible]);

    useEffect(() => {
        if (showCursor && cursorRef.current) {
            // Kill previous animations to prevent stacking
            gsap.killTweensOf(cursorRef.current);

            gsap.set(cursorRef.current, { opacity: 1 });
            gsap.to(cursorRef.current, {
                opacity: 0,
                duration: cursorBlinkDuration,
                repeat: -1,
                yoyo: true,
                ease: 'power2.inOut'
            });
        }

        return () => {
            if (cursorRef.current) gsap.killTweensOf(cursorRef.current);
        };
    }, [showCursor, cursorBlinkDuration]);

    // Simplified typing logic
    useEffect(() => {
        if (!isVisible) return;

        const currentText = textArray[currentTextIndex] || '';

        // If we are done typing this sentence
        if (currentCharIndex >= currentText.length) {
            // If we are not looping, we are done forever
            if (!loop && currentTextIndex === textArray.length - 1) {
                return;
            }
            // If we are looping, or moving to next sentence (logic for that would go here, 
            // but for this specific request we only care about typing one sentence once)
            // For now, just stop if we reached the end of the text.
            return;
        }

        const timeout = setTimeout(() => {
            setDisplayedText(currentText.slice(0, currentCharIndex + 1));
            setCurrentCharIndex(prev => prev + 1);
        }, variableSpeed ? getRandomSpeed() : typingSpeed);

        return () => clearTimeout(timeout);
    }, [
        currentCharIndex,
        currentTextIndex,
        textArray,
        isVisible,
        typingSpeed,
        variableSpeed,
        getRandomSpeed,
        loop
    ]);

    const shouldHideCursor =
        hideCursorWhileTyping && ((textArray[currentTextIndex] && currentCharIndex < textArray[currentTextIndex].length) || isDeleting);

    return createElement(
        Component,
        {
            ref: containerRef,
            className: `text-type ${className}`,
            ...props
        },
        <span className="text-type__content" style={{ color: getCurrentTextColor() || 'inherit' }}>
            {displayedText}
        </span>,
        showCursor && (
            <span
                ref={cursorRef}
                className={`text-type__cursor ${cursorClassName} ${shouldHideCursor ? 'text-type__cursor--hidden' : ''}`}
            >
                {cursorCharacter}
            </span>
        )
    );
};

export default TextType;
