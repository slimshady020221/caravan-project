const images = [
    "https://picsum.photos/1920/600?random=1",
    "https://picsum.photos/1920/600?random=2",
    "https://picsum.photos/1920/600?random=3",
];
let currentIndex = 0;
const heroElement = document.querySelector('.hero');

if (heroElement) {
    // 배경 이미지 컨테이너 역할을 할 새로운 요소 생성 (transition을 위함)
    const bgImageContainer = document.createElement('div');
    bgImageContainer.classList.add('hero-bg-image');
    heroElement.prepend(bgImageContainer); // h1, p 앞에 삽입하여 텍스트가 위로 오도록 함

    function changeBackground() {
        currentIndex = (currentIndex + 1) % images.length;
        // 새로운 이미지를 설정하고, CSS transition을 통해 부드럽게 전환
        bgImageContainer.style.backgroundImage = `url(${images[currentIndex]})`;
    }

    // 초기 이미지 설정
    bgImageContainer.style.backgroundImage = `url(${images[0]})`;
    
    // 2초 간격으로 이미지 변경 실행
    setInterval(changeBackground, 2000);
}