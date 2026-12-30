import { crossings } from '../../../sim/land/streets';

// The spare square beside the sprays holds enamel street plates and the
// longer panel painted on a brick wall. All lettering belongs to the scene.
export function notices(brush: CanvasRenderingContext2D) {
  brush.save();
  brush.textAlign = 'center';
  for (let i = 0; i < crossings.length; i++) {
    const x = i % 2 * 192, y = Math.floor(i / 2) * 19;
    brush.fillStyle = i % 4 ? '#194339' : '#234159';
    brush.fillRect(x, y, 192, 19);
    brush.fillStyle = brush.strokeStyle = '#f9efd6';
    brush.strokeRect(x + 2, y + 1, 188, 17);
    brush.font = 'bold 15px sans-serif';
    brush.fillText(crossings[i][1].toUpperCase(), x + 96, y + 15, 180);
  }
  for (let i = 0; i < 2; i++) {
    const x = 896 + 128 * i;
    brush.fillStyle = i ? '#d8b970' : '#eee5ca';
    brush.fillRect(x, 1024, 128, 128);
    brush.fillStyle = i ? '#693329' : '#293f41';
    brush.font = 'bold 27px serif';
    brush.fillText(i ? 'GRAN BAILE' : 'DOMINGO', x + 64, 1055, 118);
    brush.font = 'bold 43px sans-serif';
    brush.fillText(i ? 'SOCIAL' : 'FÚTBOL', x + 64, 1098, 118);
    brush.fillRect(x + 12, 1107, 104, 2);
    brush.font = 'bold 16px sans-serif';
    brush.fillText(i ? 'SÁBADO 22 HS' : 'EN EL CLUB', x + 64, 1131, 114);
  }

  brush.fillStyle = '#d8d3c4';
  brush.fillRect(256, 288, 128, 96);
  brush.fillStyle = '#343131';
  brush.font = 'bold 17px sans-serif';
  brush.fillText('DELEGACIÓN', 320, 317, 119);
  brush.fillText('MUNICIPAL', 320, 342, 119);
  brush.fillText('SALDUNGARAY', 320, 368, 119);
  brush.translate(0, 288);
  brush.scale(2 / 3, 1);
  brush.fillStyle = '#84a9b7';
  brush.fillRect(0, 0, 384, 96);
  brush.fillStyle = '#ecc679';
  brush.beginPath();
  brush.arc(279, 29, 21, 0, 2 * Math.PI);
  brush.fill();
  const ridge = (colour: string, points: number[][]) => {
    brush.beginPath();
    brush.moveTo(0, 96);
    for (const [x, y] of points) brush.lineTo(x, y);
    brush.lineTo(384, 96);
    brush.fillStyle = colour;
    brush.fill();
  };
  ridge('#546d70', [[0, 27], [55, 43], [82, 37], [113, 40], [174, 19], [202, 36], [231, 28], [284, 48], [384, 20]]);
  ridge('#7a884b', [[0, 58], [58, 44], [169, 52], [211, 48], [337, 58], [384, 41]]);
  ridge('#d6ac53', [[0, 58], [155, 71], [245, 56], [384, 65]]);
  ridge('#aa6943', [[0, 81], [95, 73], [157, 75], [263, 89], [384, 71]]);
  brush.fillStyle = '#f1deaf';
  brush.font = 'italic bold 29px serif';
  brush.fillText('Saldungaray', 160, 45);
  brush.translate(334, 27);
  brush.strokeStyle = '#3b4037';
  brush.lineWidth = 2;
  for (const side of [-1, 1]) {
    brush.beginPath();
    brush.moveTo(0, 2);
    brush.lineTo(side * 9, 61);
    brush.stroke();
  }
  for (let i = 0; i < 14; i++) {
    brush.rotate(Math.PI / 7);
    brush.beginPath();
    brush.moveTo(0, 0);
    brush.lineTo(0, 18);
    brush.lineTo(4, 17);
    brush.closePath();
    brush.fillStyle = '#424432';
    brush.fill();
  }
  brush.restore();
}
