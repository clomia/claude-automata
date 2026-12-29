# works-before-published — design

- **시험은 pull request의 job이다.** 병합이 배포이므로 통과하지 못한 배포는 생기지 않는다. 기각: 시험 뒤에 움직이는 배포 branch — 옮기는 일이
  하나 더 생기고, 그 사이의 `main`은 여전히 받을 수 있다.
- **받는 길까지 돈다.** 앞선 배포를 설치하고 `claude-automata update`로 받는다. settings는 지금까지의 init이 쓴 최소한으로 고정한다: 새 설정을
  요구하는 배포는 arm되지 않아 여기서 멈춘다. version을 올리지 않은 변경도 여기서 드러난다.
- **model은 흉내다.** 장치가 도는 것을 증명하고 문장이 통하는 것은 증명하지 않는다.
- **아무도 loop를 두 번 얻지 않는다.** 바뀌지 않은 file의 launch는 막는다. 본문으로 한 launch가 armed loop를 대신하려면 전처럼 off가 먼저다.
- **기억은 launch에서도 제 hook으로 온다.** anchor가 hook의 context로 오게 되어 자리를 다투기 때문이다. compaction 뒤와 같은 길이다.
- **armed는 이미 있는 file이다.** 묻는 command를 더하지 않고 그 자리를 약속한다.
